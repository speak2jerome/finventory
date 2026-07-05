"""Admin portal views."""
import secrets
import string

from django.contrib.auth import get_user_model
from django.db import models
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.admin_portal.serializers import (
    AdminCreateUserSerializer,
    AdminUserUpdateSerializer,
    FeaturePermissionSerializer,
    UserGroupCreateSerializer,
    UserGroupSerializer,
    UserSessionSerializer,
)
from apps.admin_portal.services import AdminDashboardService
from apps.core.permissions import IsAdmin
from apps.users.models import UserGroup, FeaturePermission, UserSession
from apps.users.serializers import AdminUserSerializer

User = get_user_model()


def _generate_temp_password(length=12):
    alphabet = string.ascii_letters + string.digits + "!@#$%&"
    # Ensure at least one of each required type
    pw = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%&"),
    ]
    pw += [secrets.choice(alphabet) for _ in range(length - 4)]
    # Shuffle to avoid predictable positions
    secrets.SystemRandom().shuffle(pw)
    return "".join(pw)


class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        stats = AdminDashboardService.get_platform_stats()
        return Response(stats)


class AdminUserListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = AdminUserSerializer
    queryset = User.objects.all().order_by("-created_at")

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                models.Q(email__icontains=search) |
                models.Q(first_name__icontains=search) |
                models.Q(last_name__icontains=search)
            )
        return queryset


class AdminUserDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = AdminUserSerializer
    queryset = User.objects.all()


class AdminUserOverviewView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, pk):
        user = User.objects.get(pk=pk)
        overview = AdminDashboardService.get_user_overview(user)
        return Response(overview)


class AdminCreateUserView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        serializer = AdminCreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        temp_password = _generate_temp_password()

        user = User.objects.create_user(
            email=data["email"],
            password=temp_password,
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
        )
        user.must_change_password = True

        # Assign group
        group_id = data.get("user_group")
        if group_id:
            user.user_group = UserGroup.objects.get(id=group_id)
        else:
            default_group = UserGroup.objects.filter(is_default=True).first()
            if default_group:
                user.user_group = default_group

        # Derive role from group for backward compat
        if user.user_group:
            slug = user.user_group.slug
            if slug == "admin":
                user.role = "admin"
                user.is_staff = True
            elif slug == "pro-user":
                user.role = "pro_user"
            else:
                user.role = "standard_user"

        user.save()

        # Seed default categories
        from apps.categories.services import CategoryService
        CategoryService.seed_default_categories(user)

        # Email the user their temp password (non-blocking — failures logged)
        from apps.core.email_service import send_temp_password_email
        send_temp_password_email(user, temp_password, source="admin_create")

        return Response({
            "user_id": str(user.id),
            "email": user.email,
            "temporary_password": temp_password,
        }, status=201)


class AdminResetPasswordView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        temp_password = _generate_temp_password()
        user.set_password(temp_password)
        user.must_change_password = True
        user.save(update_fields=["password", "must_change_password", "updated_at"])

        # Deactivate all sessions
        UserSession.objects.filter(user=user, is_active=True).update(is_active=False)

        # Email the user their new temp password (non-blocking — failures logged)
        from apps.core.email_service import send_temp_password_email
        send_temp_password_email(user, temp_password, source="admin_reset")

        return Response({"temporary_password": temp_password})


class AdminUserUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def patch(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        serializer = AdminUserUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Superuser protection: can't deactivate or demote the last superuser
        if user.is_superuser:
            other_superusers = User.objects.filter(is_superuser=True, is_active=True).exclude(pk=pk).count()
            is_deactivating = data.get("is_active") is False
            is_demoting = "user_group" in data and (
                not data["user_group"] or
                (data["user_group"] and not UserGroup.objects.filter(id=data["user_group"], slug="admin").exists())
            )
            if other_superusers == 0 and (is_deactivating or is_demoting):
                return Response(
                    {"error": "Cannot deactivate or demote the last superuser. Assign another superuser first."},
                    status=400,
                )

        if "is_active" in data:
            user.is_active = data["is_active"]

        if "user_group" in data:
            group_id = data["user_group"]
            if group_id:
                group = UserGroup.objects.get(id=group_id)
                user.user_group = group
                # Sync role field
                if group.slug == "admin":
                    user.role = "admin"
                    user.is_staff = True
                elif group.slug == "pro-user":
                    user.role = "pro_user"
                    user.is_staff = False
                else:
                    user.role = "standard_user"
                    user.is_staff = False
            else:
                user.user_group = None

        user.save()
        return Response(AdminUserSerializer(user).data)


class AdminGroupListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = UserGroupSerializer
    queryset = UserGroup.objects.prefetch_related("features").all()
    pagination_class = None


class AdminGroupDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = UserGroupSerializer
    queryset = UserGroup.objects.prefetch_related("features").all()

    def perform_update(self, serializer):
        serializer.save()


class AdminGroupCreateView(generics.CreateAPIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = UserGroupCreateSerializer


class AdminFeatureListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = FeaturePermissionSerializer
    queryset = FeaturePermission.objects.all()
    pagination_class = None


class AdminUserSessionsView(generics.ListAPIView):
    """Admin view: list sessions for a specific user."""
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = UserSessionSerializer
    pagination_class = None

    def get_queryset(self):
        return UserSession.objects.filter(user_id=self.kwargs["pk"], is_active=True)
