"""Category views."""
from django.db.models import Q
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.categories.models import Category
from apps.categories.serializers import CategoryCreateSerializer, CategorySerializer
from apps.categories.services import CategoryService


class CategoryListCreateView(generics.ListCreateAPIView):
    """GET /api/v1/categories/ — list; POST — create."""

    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CategoryCreateSerializer
        return CategorySerializer

    def get_queryset(self):
        user = self.request.user
        qs = Category.objects.filter(
            Q(user=user) | Q(user__isnull=True, is_system=True)
        )
        category_type = self.request.query_params.get("type")
        if category_type:
            qs = qs.filter(category_type=category_type)
        return qs

    def perform_create(self, serializer):
        CategoryService.create_category(
            user=self.request.user,
            **serializer.validated_data,
        )


class CategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/v1/categories/{id}/

    System categories (user is NULL, is_system=True) are readable by all
    authenticated users but cannot be modified or deleted except by staff.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = CategorySerializer

    def get_queryset(self):
        return Category.objects.filter(
            Q(user=self.request.user) | Q(user__isnull=True, is_system=True)
        )

    def perform_update(self, serializer):
        instance = serializer.instance
        if instance.is_system and not self.request.user.is_staff:
            raise PermissionDenied("System categories cannot be modified.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.is_system and not self.request.user.is_staff:
            raise PermissionDenied("System categories cannot be deleted.")
        instance.soft_delete()


class EmojiSuggestView(APIView):
    """GET /api/v1/categories/suggest-emoji/?name=...&type=..."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        name = request.query_params.get("name", "")
        category_type = request.query_params.get("type", "expense")
        if not name:
            return Response({"emoji": "\U0001f4cc"})
        from apps.categories.emoji_mapper import suggest_emoji

        emoji = suggest_emoji(name, category_type)
        return Response({"emoji": emoji})
