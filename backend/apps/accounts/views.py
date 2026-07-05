"""Account views."""
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Account
from apps.accounts.serializers import (
    AccountCreateSerializer,
    AccountDetailSerializer,
    AccountSummarySerializer,
    AccountUpdateSerializer,
)
from apps.accounts.services import AccountService
from apps.core.mixins import OwnerQuerySetMixin
from apps.core.permissions import IsOwner


class AccountListCreateView(OwnerQuerySetMixin, generics.ListCreateAPIView):
    """GET /api/v1/accounts/ — list; POST — create."""

    queryset = Account.objects.all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return AccountCreateSerializer
        return AccountSummarySerializer

    def perform_create(self, serializer):
        AccountService.create_account(
            user=self.request.user,
            **serializer.validated_data,
        )


class AccountDetailView(OwnerQuerySetMixin, generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/v1/accounts/{id}/"""

    queryset = Account.objects.all()
    permission_classes = [IsAuthenticated, IsOwner]

    def get_serializer_class(self):
        if self.request.method in ("PATCH", "PUT"):
            return AccountUpdateSerializer
        return AccountDetailSerializer

    def perform_update(self, serializer):
        AccountService.update_account(self.get_object(), **serializer.validated_data)

    def perform_destroy(self, instance):
        AccountService.soft_delete_account(instance)


class AccountRecalculateView(APIView):
    """POST /api/v1/accounts/{id}/recalculate/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        account = Account.objects.get(pk=pk, user=request.user)
        new_balance = AccountService.recalculate_balance(account)
        return Response({"balance": str(new_balance)})
