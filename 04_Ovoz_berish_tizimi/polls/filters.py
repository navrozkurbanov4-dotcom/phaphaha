import django_filters as filters
from django.utils import timezone

from .models import Poll


class PollFilter(filters.FilterSet):
    is_open = filters.BooleanFilter(method="filter_is_open", label="Ovoz berish ochiq")
    ends_after = filters.DateFilter(field_name="ends_at", lookup_expr="date__gte")

    class Meta:
        model = Poll
        fields = ["owner"]

    def filter_is_open(self, queryset, name, value):
        if value:
            return queryset.filter(is_active=True, ends_at__gt=timezone.now())
        return queryset.exclude(is_active=True, ends_at__gt=timezone.now())
