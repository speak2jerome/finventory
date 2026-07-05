"""Transaction views."""
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Account
from apps.categories.models import Category
from apps.core.mixins import OwnerQuerySetMixin
from apps.core.permissions import IsOwner
from apps.ledger.models import Transaction
from apps.ledger.serializers import (
    TransactionCreateSerializer,
    TransactionDetailSerializer,
    TransactionListSerializer,
    VoidTransactionSerializer,
)
from apps.ledger.services import TransactionService


class TransactionListCreateView(OwnerQuerySetMixin, generics.ListCreateAPIView):
    """GET /api/v1/transactions/ — list; POST — create."""

    queryset = Transaction.objects.select_related("account", "category").all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return TransactionCreateSerializer
        return TransactionListSerializer

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        params = self.request.query_params

        if params.get("date_from"):
            queryset = queryset.filter(date__gte=params["date_from"])
        if params.get("date_to"):
            queryset = queryset.filter(date__lte=params["date_to"])
        if params.get("transaction_type"):
            queryset = queryset.filter(transaction_type=params["transaction_type"])
        if params.get("account_id"):
            queryset = queryset.filter(account_id=params["account_id"])
        if params.get("category_id"):
            queryset = queryset.filter(category_id=params["category_id"])
        if params.get("status"):
            queryset = queryset.filter(status=params["status"])
        if params.get("search"):
            queryset = queryset.filter(description__icontains=params["search"])

        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        account = Account.objects.get(
            pk=data["account_id"], user=request.user
        )
        to_account = None
        if data.get("to_account_id"):
            to_account = Account.objects.get(
                pk=data["to_account_id"], user=request.user
            )
        category = None
        if data.get("category_id"):
            category = Category.objects.get(
                pk=data["category_id"],
            )
            # Verify category belongs to this user or is a system-level category
            if category.user is not None and category.user != request.user:
                return Response(
                    {"detail": "Category does not belong to this user."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        txn = TransactionService.create_transaction(
            user=request.user,
            account=account,
            transaction_type=data["transaction_type"],
            amount=data["amount"],
            date=data["date"],
            description=data["description"],
            notes=data.get("notes", ""),
            category=category,
            to_account=to_account,
            reference_number=data.get("reference_number", ""),
        )
        return Response(
            TransactionDetailSerializer(txn).data,
            status=status.HTTP_201_CREATED,
        )


class TransactionDetailView(OwnerQuerySetMixin, generics.RetrieveAPIView):
    """GET /api/v1/transactions/{id}/"""

    queryset = Transaction.objects.select_related(
        "account", "to_account", "category"
    ).all()
    permission_classes = [IsAuthenticated, IsOwner]
    serializer_class = TransactionDetailSerializer


class TransactionVoidView(APIView):
    """POST /api/v1/transactions/{id}/void/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        txn = Transaction.objects.get(pk=pk, user=request.user)
        serializer = VoidTransactionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            txn = TransactionService.void_transaction(
                txn, reason=serializer.validated_data.get("reason", "")
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response(TransactionDetailSerializer(txn).data)


class TransactionSummaryView(APIView):
    """GET /api/v1/transactions/summary/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        summary = TransactionService.get_balance_summary(request.user)
        return Response(summary)
