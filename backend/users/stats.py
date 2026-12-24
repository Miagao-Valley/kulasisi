from core.models import Vote
from dictionary.models import Definition, Word
from phrases.models import Phrase, Translation
from utils.subqueries import related_total

from .reputation import reputation_expression


def user_stats():
    """Expressions for the stats shown on a user."""
    return {
        "reputation": reputation_expression(),
        "phrase_count": related_total(Phrase.objects.all(), "contributor"),
        "translation_count": related_total(Translation.objects.all(), "contributor"),
        "word_count": related_total(Word.objects.all(), "contributor"),
        "definition_count": related_total(Definition.objects.all(), "contributor"),
        "vote_count": related_total(Vote.objects.all(), "user"),
    }
