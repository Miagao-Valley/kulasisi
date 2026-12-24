from drf_spectacular.utils import extend_schema, PolymorphicProxySerializer
from django.shortcuts import get_object_or_404
from django.db.models import Case, FloatField, Value, When
from rest_framework.generics import GenericAPIView, ListCreateAPIView
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from phrases.models import Phrase, Translation
from dictionary.models import Word, Definition
from languages.models import Language
from .serializers import VoteSerializer
from phrases.serializers import PhraseSerializer
from dictionary.serializers import WordSerializer
from core.pagination import CustomPagination
from utils.ranking import hot_score
from utils.subqueries import net_votes


@extend_schema(
    responses=PolymorphicProxySerializer(
        component_name="HomeFeed",
        serializers=[
            PhraseSerializer,
            WordSerializer,
        ],
        resource_type_field_name="entry_type",
    )
)
class HomeFeedView(GenericAPIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    # Override to prevent queryset requirement.
    queryset = Phrase.objects.none()

    LANGUAGE_BOOST = 1.1

    def get(self, request):
        feed = self.rank(Phrase, "phrase").union(self.rank(Word, "word"), all=True)

        paginator = CustomPagination()
        page = paginator.paginate_queryset(
            feed.order_by("-score", "entry_type", "-pk"), request, view=self
        )

        entries = {
            **self.serialize(PhraseSerializer, Phrase, "phrase", page),
            **self.serialize(WordSerializer, Word, "word", page),
        }
        keys = [(item["entry_type"], item["pk"]) for item in page]
        return paginator.get_paginated_response(
            [entries[key] for key in keys if key in entries]
        )

    def rank(self, model, entry_type):
        """Scores entries by hotness, with a boost for the user's languages."""
        user = self.request.user
        proficiencies = (
            user.language_proficiencies.all() if user.is_authenticated else []
        )
        boost = Case(
            *[
                When(lang=p.lang_id, then=Value(self.LANGUAGE_BOOST + p.level / 10_000))
                for p in proficiencies
            ],
            default=Value(1.0),
            output_field=FloatField(),
        )
        return (
            model.objects.annotate(
                votes_total=net_votes(model),
                entry_type=Value(entry_type),
                score=hot_score("votes_total", "created_at") * boost,
            )
            .order_by()
            .values("pk", "entry_type", "score")
        )

    def serialize(self, serializer_class, model, entry_type, page):
        ids = [item["pk"] for item in page if item["entry_type"] == entry_type]
        serializer = serializer_class(
            model.objects.filter(pk__in=ids),
            many=True,
            context=self.get_serializer_context(),
        )
        return {(entry_type, data["id"]): data for data in serializer.data}


class ListCreateVoteView(ListCreateAPIView):
    serializer_class = VoteSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = None

    def get_queryset(self):
        view_kwargs = self.kwargs
        target_object = self.get_target_object(view_kwargs)
        return target_object.votes.all()

    def get_target_object(self, view_kwargs):
        """Retrieves the target object (Phrase, Translation, Word, or Definition) based on the URL parameters."""
        if "phrase_pk" in view_kwargs:
            return get_object_or_404(Phrase, id=view_kwargs["phrase_pk"])
        elif "translation_pk" in view_kwargs:
            return get_object_or_404(Translation, id=view_kwargs["translation_pk"])
        elif "word" in view_kwargs and "lang" in view_kwargs:
            lang = get_object_or_404(Language, code=view_kwargs["lang"])
            return get_object_or_404(Word, lang=lang, word=view_kwargs["word"])
        elif "definition_pk" in view_kwargs:
            return get_object_or_404(Definition, id=view_kwargs["definition_pk"])
        else:
            raise ValueError("Invalid target for votes.")
