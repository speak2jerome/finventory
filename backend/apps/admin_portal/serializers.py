"""Admin portal serializers."""
from rest_framework import serializers
from apps.users.models import User, UserGroup, FeaturePermission, UserSession


class AdminCreateUserSerializer(serializers.Serializer):
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=100, required=False, default="")
    last_name = serializers.CharField(max_length=100, required=False, default="")
    user_group = serializers.UUIDField(required=False, allow_null=True)

    def validate_email(self, value):
        value = value.lower().strip()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_user_group(self, value):
        if value:
            if not UserGroup.objects.filter(id=value).exists():
                raise serializers.ValidationError("Invalid group ID.")
        return value


class AdminUserUpdateSerializer(serializers.Serializer):
    is_active = serializers.BooleanField(required=False)
    user_group = serializers.UUIDField(required=False, allow_null=True)

    def validate_user_group(self, value):
        if value:
            if not UserGroup.objects.filter(id=value).exists():
                raise serializers.ValidationError("Invalid group ID.")
        return value


class FeaturePermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeaturePermission
        fields = ["id", "code", "name", "description", "category", "is_active"]


class UserGroupSerializer(serializers.ModelSerializer):
    features = FeaturePermissionSerializer(many=True, read_only=True)
    feature_ids = serializers.PrimaryKeyRelatedField(
        queryset=FeaturePermission.objects.all(),
        many=True, write_only=True, required=False, source="features"
    )
    users_count = serializers.SerializerMethodField()

    class Meta:
        model = UserGroup
        fields = ["id", "name", "slug", "description", "features", "feature_ids",
                  "is_default", "priority", "users_count", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_users_count(self, obj):
        return obj.users.count()


class UserGroupCreateSerializer(serializers.ModelSerializer):
    """Create a user group.

    The frontend no longer asks admins for a slug — slugs are derived
    automatically from the name. ``slug`` remains accepted for callers
    that supply one explicitly (e.g. seeders or scripts), but if it's
    omitted (or blank) we generate a unique slug from the name.
    """

    feature_ids = serializers.PrimaryKeyRelatedField(
        queryset=FeaturePermission.objects.all(),
        many=True, required=False
    )
    slug = serializers.SlugField(required=False, allow_blank=True)

    class Meta:
        model = UserGroup
        fields = ["name", "slug", "description", "feature_ids", "is_default", "priority"]

    def validate_name(self, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("Name is required.")
        return cleaned

    def validate(self, attrs):
        from django.utils.text import slugify

        # If the client did not supply a slug (or sent an empty one),
        # derive it from the name. We then ensure uniqueness by suffixing
        # -2, -3, … if necessary.
        if not attrs.get("slug"):
            base = slugify(attrs.get("name", "")) or "group"
            slug = base
            n = 2
            while UserGroup.objects.filter(slug=slug).exists():
                slug = f"{base}-{n}"
                n += 1
            attrs["slug"] = slug
        return attrs

    def create(self, validated_data):
        feature_ids = validated_data.pop("feature_ids", [])
        group = UserGroup.objects.create(**validated_data)
        if feature_ids:
            group.features.set(feature_ids)
        return group


class UserSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSession
        fields = ["id", "device_info", "ip_address", "last_active", "is_active", "created_at"]
