from dataclasses import dataclass

from django.contrib.contenttypes.models import ContentType
from django.db.models import Sum, prefetch_related_objects
from rest_framework import serializers

from core.models import Vote
from users.reputation import get_reputations


@dataclass
class EntryStats:
    vote_count: int
    user_vote: int
    contributor_reputation: int


class EntryListSerializer(serializers.ListSerializer):
    """Loads what all entries need up front, instead of once per entry."""

    def to_representation(self, data):
        entries = list(data)
        self.child.load(entries)
        return super().to_representation(entries)


# Not a docstring, because it would show up as the description in the API schema.
#
# Shared fields of the entry serializers (Phrase, Translation, Word, Definition).
# Everything is loaded in a fixed number of queries, however many entries there are.
class EntrySerializerMixin:

    def get_prefetches(self):
        """Relations that the serializer reads."""
        return ["lang", "contributor"]

    def load(self, entries):
        if not entries:
            return

        prefetch_related_objects(entries, *self.get_prefetches())

        votes = Vote.objects.filter(
            content_type=ContentType.objects.get_for_model(entries[0]),
            object_id__in=[entry.pk for entry in entries],
        )
        vote_counts = dict(votes.values_list("object_id").annotate(Sum("value")))

        request = self.context.get("request")
        user_votes = {}
        if request and request.user.is_authenticated:
            user_votes = dict(
                votes.filter(user=request.user).values_list("object_id", "value")
            )

        reputations = get_reputations({entry.contributor_id for entry in entries})

        for entry in entries:
            entry.stats = EntryStats(
                vote_count=vote_counts.get(entry.pk, 0),
                user_vote=user_votes.get(entry.pk, 0),
                contributor_reputation=reputations[entry.contributor_id],
            )

    def loaded(self, entry):
        """Returns the entry, loading it first if it isn't part of a list."""
        if not hasattr(entry, "stats"):
            self.load([entry])
        return entry

    def get_contributor_reputation(self, obj) -> int:
        return self.loaded(obj).stats.contributor_reputation

    def get_vote_count(self, obj) -> int:
        return self.loaded(obj).stats.vote_count

    def get_user_vote(self, obj) -> int:
        return self.loaded(obj).stats.user_vote


def best_per_language(items, field):
    """Maps each language to its item with the most votes, best voted language first."""
    best = {}
    for item in items:
        current = best.get(item.lang.code)
        if current is None or item.net_votes > current.net_votes:
            best[item.lang.code] = item

    ranked = sorted(best.items(), key=lambda pair: pair[1].net_votes, reverse=True)
    return {code: getattr(item, field) for code, item in ranked}
