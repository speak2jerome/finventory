"""Category URL patterns."""
from django.urls import path

from apps.categories.views import CategoryDetailView, CategoryListCreateView, EmojiSuggestView

urlpatterns = [
    path("", CategoryListCreateView.as_view(), name="category-list-create"),
    path("suggest-emoji/", EmojiSuggestView.as_view(), name="suggest-emoji"),
    path("<uuid:pk>/", CategoryDetailView.as_view(), name="category-detail"),
]
