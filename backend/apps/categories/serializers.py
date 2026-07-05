"""Category serializers."""
from rest_framework import serializers

from apps.categories.models import Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            "id", "name", "category_type", "parent", "icon", "color",
            "is_system", "sort_order", "created_at",
        ]
        read_only_fields = ["id", "is_system", "created_at"]


class CategoryCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["name", "category_type", "parent", "icon", "color", "sort_order"]
