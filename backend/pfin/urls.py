"""Root URL configuration for pfin project."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # API v1
    path("api/v1/auth/", include("apps.users.urls_auth")),
    path("api/v1/users/", include("apps.users.urls_users")),
    path("api/v1/legal/", include("apps.users.urls_legal")),
    path("api/v1/accounts/", include("apps.accounts.urls")),
    path("api/v1/categories/", include("apps.categories.urls")),
    path("api/v1/transactions/", include("apps.ledger.urls")),
    path("api/v1/recurring/", include("apps.recurring.urls")),
    path("api/v1/investments/", include("apps.investments.urls")),
    path("api/v1/liabilities/", include("apps.liabilities.urls")),
    path("api/v1/goals/", include("apps.goals.urls")),
    path("api/v1/wealth/", include("apps.wealth.urls")),
    path("api/v1/reports/", include("apps.reports.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
    path("api/v1/admin/", include("apps.admin_portal.urls")),
    path("api/v1/admin/dbops/", include("apps.dbops.urls")),
    path("api/v1/admin/db-console/", include("apps.db_console.urls")),
    path("api/v1/calculators/", include("apps.core.urls_calculators")),
    path("api/v1/tax/", include("apps.core.urls_tax")),
]
