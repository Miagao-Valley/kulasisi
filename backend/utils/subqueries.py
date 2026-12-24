from django.db.models import Count, IntegerField, OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce


def related_total(queryset, field, aggregate=None, output_field=None):
    """
    Aggregates the rows of `queryset` whose `field` is the outer row, or 0 if none.

    Each total is its own subquery, so several can be combined without their joins
    multiplying each other.
    """
    output_field = output_field or IntegerField()
    totals = (
        queryset.filter(**{field: OuterRef("pk")})
        .order_by()
        .values(field)
        .annotate(total=aggregate or Count("pk"))
        .values("total")
    )
    return Coalesce(
        Subquery(totals, output_field=output_field), 0, output_field=output_field
    )


def net_votes(model):
    """Upvotes minus downvotes for an entry model."""
    return related_total(model.objects.all(), "pk", Sum("votes__value"))
