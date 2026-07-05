"""URL patterns for the legal endpoints (Terms of Service / Privacy Policy)."""
from django.urls import path

from apps.users.views_legal import AcceptTermsView, CurrentTermsView

urlpatterns = [
    path("terms/", CurrentTermsView.as_view(), name="legal-terms"),
    path("terms/accept/", AcceptTermsView.as_view(), name="legal-terms-accept"),
]
