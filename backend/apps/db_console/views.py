"""Admin endpoints for the read-only DB console.

Routes (all under ``/api/v1/admin/db-console/`` and admin-only):

* ``POST  request-access/``  — issue and email a new OTP
* ``POST  confirm-access/``  — verify the OTP, return a 2-hour client_token
* ``POST  revoke/``          — revoke the current session
* ``GET   schema/``          — return tables + columns for autocomplete
* ``POST  query/``           — execute a sanitized read-only SELECT
* ``GET   history/``         — return the user's last 100 queries

The session token is sent in the ``X-DB-Console-Token`` header for
the schema/query/history routes. ``request-access`` and
``confirm-access`` only require the JWT (admin) — they don't need the
console token because they're the gate that issues it.
"""
from __future__ import annotations

from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAdmin
from apps.core.utils import get_client_ip
from apps.db_console.models import (
    DBConsoleAccessSession,
    DBConsoleQuery,
)
from apps.db_console.security import QueryRejected
from apps.db_console.serializers import (
    ConfirmAccessSerializer,
    QueryHistorySerializer,
    RunQuerySerializer,
)
from apps.db_console.services import (
    DBConsoleAccessService,
    DBConsoleQueryService,
)


CONSOLE_TOKEN_HEADER = "HTTP_X_DB_CONSOLE_TOKEN"


def _require_session(request) -> DBConsoleAccessSession | Response:
    token = request.META.get(CONSOLE_TOKEN_HEADER, "")
    try:
        return DBConsoleAccessService.validate_session(request.user, token)
    except ValueError as exc:
        return Response(
            {"detail": str(exc), "code": "session_invalid"},
            status=status.HTTP_401_UNAUTHORIZED,
        )


class RequestAccessView(APIView):
    """``POST request-access/`` — issue and email a new OTP."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        try:
            ttl = DBConsoleAccessService.request_access(
                request.user, requested_ip=get_client_ip(request),
            )
        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "detail": (
                    "We sent a 6-digit code to your email. Enter it below to "
                    "unlock the read-only DB console for the next 2 hours."
                ),
                "ttl_minutes": ttl,
            },
            status=status.HTTP_200_OK,
        )


class ConfirmAccessView(GenericAPIView):
    """``POST confirm-access/`` — verify OTP and issue a client token."""

    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = ConfirmAccessSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = DBConsoleAccessService.confirm_access(
                request.user,
                otp=serializer.validated_data["otp"],
                granted_ip=get_client_ip(request),
            )
        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "client_token": token,
                "ttl_hours": DBConsoleAccessSession.SESSION_TTL_HOURS,
            },
            status=status.HTTP_200_OK,
        )


class RevokeAccessView(APIView):
    """``POST revoke/`` — revoke the current session token (best-effort)."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        token = request.META.get(CONSOLE_TOKEN_HEADER, "")
        if token:
            DBConsoleAccessService.revoke_session(request.user, token)
        return Response(status=status.HTTP_204_NO_CONTENT)


class SchemaView(APIView):
    """``GET schema/`` — return {table_name: [column_name, ...]} for autocomplete."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        session_or_resp = _require_session(request)
        if isinstance(session_or_resp, Response):
            return session_or_resp
        try:
            schema = DBConsoleQueryService.schema_introspection()
        except Exception as exc:
            return Response(
                {"detail": f"Could not introspect schema: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response({"tables": schema})


class RunQueryView(GenericAPIView):
    """``POST query/`` — execute a sanitised, paginated, read-only SELECT."""

    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = RunQuerySerializer

    def post(self, request):
        session_or_resp = _require_session(request)
        if isinstance(session_or_resp, Response):
            return session_or_resp

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = DBConsoleQueryService.execute(
                user=request.user,
                sql=serializer.validated_data["sql"],
                page=serializer.validated_data.get("page") or 1,
                page_size=serializer.validated_data.get("page_size") or 100,
            )
        except QueryRejected as exc:
            return Response(
                {"detail": str(exc), "code": "query_rejected"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(result, status=status.HTTP_200_OK)


class QueryHistoryView(APIView):
    """``GET history/`` — return the user's last 100 queries."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        session_or_resp = _require_session(request)
        if isinstance(session_or_resp, Response):
            return session_or_resp
        rows = (
            DBConsoleQuery.objects.filter(user=request.user)
            .order_by("-executed_at")[: DBConsoleQuery.HISTORY_LIMIT_PER_USER]
        )
        return Response({"queries": QueryHistorySerializer(rows, many=True).data})
