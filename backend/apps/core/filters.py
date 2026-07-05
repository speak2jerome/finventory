"""Shared filter classes."""
import django_filters


class DateRangeFilterMixin(django_filters.FilterSet):
    """Adds date_from and date_to filters for a 'date' field."""

    date_from = django_filters.DateFilter(field_name="date", lookup_expr="gte")
    date_to = django_filters.DateFilter(field_name="date", lookup_expr="lte")


class AmountRangeFilterMixin(django_filters.FilterSet):
    """Adds amount_min and amount_max filters."""

    amount_min = django_filters.NumberFilter(field_name="amount", lookup_expr="gte")
    amount_max = django_filters.NumberFilter(field_name="amount", lookup_expr="lte")
