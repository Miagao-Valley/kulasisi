from django.db.models import Case, IntegerField, Sum, When

from utils.subqueries import related_total

UPVOTE_POINT = 10
DOWNVOTE_POINT = -2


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

    reputation = related_total(Phrase.objects.all(), "contributor")
    reputation += related_total(Translation.objects.all(), "contributor")
    for model in (Phrase, Translation, Word, Definition):
        reputation += related_total(model.objects.all(), "contributor", vote_points)
    return reputation


def get_reputations(user_ids):
    """Maps each user ID to the user's reputation."""
    from .models import User

    return dict(
        User.objects.filter(pk__in=user_ids)
        .annotate(reputation=reputation_expression())
        .values_list("pk", "reputation")
    )
