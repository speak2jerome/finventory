"""Views for the legal endpoints (Terms of Service / Privacy Policy)."""
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.utils import get_client_ip
from apps.users.legal_content import (
    CURRENT_TERMS_EFFECTIVE_DATE,
    CURRENT_TERMS_MARKDOWN,
    CURRENT_TERMS_TITLE,
    CURRENT_TERMS_VERSION,
)
from apps.users.serializers import AcceptTermsSerializer, UserProfileSerializer
from apps.users.services import TermsService


class CurrentTermsView(APIView):
    """GET /api/v1/legal/terms/

    Returns the current Terms of Service / Privacy Policy in Markdown,
    along with the version string the client should send back when the
    user accepts. Public — anyone, including unauthenticated visitors,
    can read the legal text.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "version": CURRENT_TERMS_VERSION,
                "effective_date": CURRENT_TERMS_EFFECTIVE_DATE,
                "title": CURRENT_TERMS_TITLE,
                "content_markdown": CURRENT_TERMS_MARKDOWN,
            },
            status=status.HTTP_200_OK,
        )


class AcceptTermsView(generics.GenericAPIView):
    """POST /api/v1/legal/terms/accept/

    Records the authenticated user's acceptance of the current Terms.
    Idempotent at the version level: re-accepting the same version
    just refreshes the timestamp. The view returns the user's updated
    profile so the client can refresh its local state without a
    follow-up GET /users/me/.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = AcceptTermsSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            TermsService.accept_terms(
                request.user,
                version=serializer.validated_data["version"],
                ip=get_client_ip(request),
            )
        except ValueError as e:
            return Response(
                {"detail": str(e), "current_version": CURRENT_TERMS_VERSION},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "detail": "Terms accepted.",
                "user": UserProfileSerializer(request.user).data,
            },
            status=status.HTTP_200_OK,
        )
