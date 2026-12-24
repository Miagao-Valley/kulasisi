from django.db.models import Case, Count, IntegerField, OuterRef, Subquery, Sum, When
from django.db.models.functions import Coalesce

UPVOTE_POINT = 10
DOWNVOTE_POINT = -2


def _per_contributor(model, aggregate):
    """Aggregates a contributor's entries in a subquery, so that joins don't multiply."""
    totals = (
        model.objects.filter(contributor=OuterRef("pk"))
        .order_by()
        .values("contributor")
        .annotate(total=aggregate)
        .values("total")
    )
    return Coalesce(Subquery(totals, output_field=IntegerField()), 0)


def reputation_expression():
    """
    Expression for a user's reputation: a point for each phrase and translation,
    plus points for the votes received on all of their entries.
    """
    # Imported here because these models depend on the user model.
    from dictionary.models import Definition, Word
    from phrases.models import Phrase, Translation

    vote_points = Sum(
        Case(
            When(votes__value=1, then=UPVOTE_POINT),
            When(votes__value=-1, then=DOWNVOTE_POINT),
            default=0,
            output_field=IntegerField(),
        )
    )

    reputation = _per_contributor(Phrase, Count("pk"))
    reputation += _per_contributor(Translation, Count("pk"))
    for model in (Phrase, Translation, Word, Definition):
        reputation += _per_contributor(model, vote_points)
    return reputation
