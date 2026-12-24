from django.db.models import Avg, FloatField
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics
from rest_framework.filters import SearchFilter, OrderingFilter

from dictionary.models import Definition, Word
from phrases.models import Phrase, Translation
from utils.subqueries import related_total

from .models import Language, LanguageProficiency
from .serializers import LanguageSerializer


def languages_with_stats():
    proficiencies = LanguageProficiency.objects.all()
    return Language.objects.annotate(
        user_count=related_total(proficiencies, "lang"),
        avg_proficiency=related_total(
            proficiencies, "lang", Avg("level"), FloatField()
        ),
        phrase_count=related_total(Phrase.objects.all(), "lang"),
        translation_count=related_total(Translation.objects.all(), "lang"),
        word_count=related_total(Word.objects.all(), "lang"),
        definition_count=related_total(Definition.objects.all(), "lang"),
        **{
            f"level_{level}_count": related_total(
                proficiencies.filter(level=level), "lang"
            )
            for level, _ in LanguageProficiency.PROFICIENCY_CHOICES
        },
    )


class ListLanguageView(generics.ListAPIView):
    queryset = Language.objects.all()
    serializer_class = LanguageSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ["code", "name"]
    ordering_fields = [
        "name",
        "user_count",
        "avg_proficiency",
        "phrase_count",
        "translation_count",
        "word_count",
        "definition_count",
    ]
    ordering = ["code"]

    def get_queryset(self):
        return languages_with_stats()


class RetrieveLanguageView(generics.RetrieveAPIView):
    queryset = Language.objects.all()
    serializer_class = LanguageSerializer
    lookup_field = "code"

    def get_queryset(self):
        return languages_with_stats()
