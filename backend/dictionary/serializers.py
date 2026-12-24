from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import serializers

from .models import Word, Definition, PartOfSpeech, normalize_word, word_validator
from users.models import User
from languages.models import Language
from core.entries import EntryListSerializer, EntrySerializerMixin, best_per_language
from utils.subqueries import net_votes
from core.serializers import DynamicFieldsSerializer


class PartOfSpeechSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartOfSpeech
        fields = [
            "abbr",
            "name",
            "description",
        ]

    def update(self, instance, validated_data):
        validated_data.pop("code", None)
        validated_data.pop("name", None)
        return super().update(instance, validated_data)


class WordSerializer(EntrySerializerMixin, DynamicFieldsSerializer):
    word = serializers.CharField(
        max_length=64,
        required=False,
        validators=[word_validator],
        help_text="The word being defined.",
    )
    lang = serializers.SlugRelatedField(
        queryset=Language.objects.all(),
        slug_field="code",
        required=False,
        help_text="The language code of the word.",
    )
    contributor = serializers.SlugRelatedField(
        slug_field="username",
        read_only=True,
        help_text="The username of the contributor.",
    )
    contributor_reputation = serializers.SerializerMethodField(
        help_text="Reputation score of the contributor."
    )
    parts_of_speech = serializers.SerializerMethodField(
        help_text="Parts of speech for the word."
    )
    vote_count = serializers.SerializerMethodField(
        help_text="Number of upvotes minus downvotes."
    )
    user_vote = serializers.SerializerMethodField(
        help_text="The user's vote for the word."
    )
    best_definitions = serializers.SerializerMethodField(
        help_text="Best definitions based on votes in different languages."
    )
    definition_count = serializers.SerializerMethodField(
        help_text="Total number of definitions."
    )

    class Meta:
        model = Word
        list_serializer_class = EntryListSerializer
        fields = [
            "id",
            "word",
            "lang",
            "contributor",
            "contributor_reputation",
            "parts_of_speech",
            "source_title",
            "source_link",
            "created_at",
            "updated_at",
            "vote_count",
            "user_vote",
            "best_definitions",
            "definition_count",
        ]
        extra_kwargs = {
            "contributor": {"read_only": True},
            "vote_count": {"read_only": True},
            "user_vote": {"read_only": True},
        }

    def get_prefetches(self):
        definitions = Definition.objects.select_related("lang", "pos").order_by("pk")
        return [
            *super().get_prefetches(),
            Prefetch(
                "definitions",
                queryset=definitions.annotate(net_votes=net_votes(Definition)),
            ),
        ]

    def validate_word(self, value):
        return normalize_word(value)

    def get_parts_of_speech(self, obj: Word) -> list[str]:
        return [
            definition.pos.abbr
            for definition in self.loaded(obj).definitions.all()
            if definition.pos
        ]

    def get_best_definitions(self, obj: Word) -> dict[str, str]:
        return best_per_language(self.loaded(obj).definitions.all(), "description")

    def get_definition_count(self, obj: Word) -> int:
        return len(self.loaded(obj).definitions.all())

    def update(self, instance, validated_data):
        # Make 'word' and 'lang' fields immutable
        validated_data.pop("word", None)
        validated_data.pop("lang", None)
        return super().update(instance, validated_data)


class WordHistorySerializer(serializers.ModelSerializer):
    history_user = serializers.SlugRelatedField(
        queryset=User.objects.all(),
        slug_field="username",
        required=False,
        help_text="The username of the user who made the change.",
    )

    class Meta:
        model = Word.history.model
        fields = ["history_id", "word", "history_user", "history_date"]


class DefinitionSerializer(EntrySerializerMixin, serializers.ModelSerializer):
    word = WordSerializer(
        required=False, fields=["word", "lang"], help_text="The word being defined."
    )
    lang = serializers.SlugRelatedField(
        queryset=Language.objects.all(),
        slug_field="code",
        required=False,
        help_text="The language of the definition.",
    )
    contributor = serializers.SlugRelatedField(
        slug_field="username",
        read_only=True,
        help_text="The username of the contributor.",
    )
    contributor_reputation = serializers.SerializerMethodField(
        help_text="Reputation score of the contributor."
    )
    pos = serializers.SlugRelatedField(
        queryset=PartOfSpeech.objects.all(),
        slug_field="abbr",
        required=False,
        allow_null=True,
        help_text="The part of speech for the definition.",
    )
    synonyms = serializers.SlugRelatedField(
        slug_field="word",
        many=True,
        required=False,
        read_only=True,
        help_text="Synonyms of the word.",
    )
    antonyms = serializers.SlugRelatedField(
        slug_field="word",
        many=True,
        required=False,
        read_only=True,
        help_text="Antonyms of the word.",
    )
    vote_count = serializers.SerializerMethodField(
        help_text="Number of upvotes minus downvotes."
    )
    user_vote = serializers.SerializerMethodField(
        help_text="The user's vote for the definition."
    )

    class Meta:
        model = Definition
        list_serializer_class = EntryListSerializer
        fields = [
            "id",
            "word",
            "lang",
            "description",
            "contributor",
            "contributor_reputation",
            "pos",
            "synonyms",
            "antonyms",
            "usage_note",
            "source_title",
            "source_link",
            "created_at",
            "updated_at",
            "vote_count",
            "user_vote",
        ]
        extra_kwargs = {
            "contributor": {"read_only": True},
            "vote_count": {"read_only": True},
            "user_vote": {"read_only": True},
        }

    def get_prefetches(self):
        return [
            *super().get_prefetches(),
            "word__lang",
            "pos",
            "synonyms",
            "antonyms",
        ]

    def to_internal_value(self, data):
        data = data.copy()
        lang_code = data.get("lang", self.instance.lang.code if self.instance else None)

        word_data = data.pop("word", None)
        related_words = self.pop_related_words(data)

        processed_data = super().to_internal_value(data)

        if word_data:
            word_object = get_object_or_404(
                Word, word=word_data["word"], lang__code=word_data["lang"]
            )
            processed_data["word"] = word_object

        for field, words in related_words.items():
            processed_data[field] = [
                get_object_or_404(Word, word=word, lang__code=lang_code)
                for word in words
            ]

        return processed_data

    def pop_related_words(self, data):
        """Takes the synonyms and antonyms out of the data. Missing ones are left out."""
        related_words = {}
        for field in ("synonyms", "antonyms"):
            if field not in data:
                continue
            words = data.pop(field)
            if not isinstance(words, list) or not all(
                isinstance(word, str) for word in words
            ):
                raise serializers.ValidationError({field: ["Must be a list of words."]})
            related_words[field] = set(words)

        def saved_words(field):
            if not self.instance:
                return set()
            return set(getattr(self.instance, field).values_list("word", flat=True))

        # Compare with the saved words for a field that isn't being changed.
        synonyms, antonyms = (
            related_words.get(field, saved_words(field))
            for field in ("synonyms", "antonyms")
        )
        overlap = synonyms & antonyms
        if overlap:
            raise serializers.ValidationError(
                {
                    "non_field_errors": [
                        f"These words can't be both synonyms and antonyms: {', '.join(sorted(overlap))}"
                    ]
                }
            )

        return related_words

    def update(self, instance, validated_data):
        # Make 'lang' and 'word' fields immutable
        validated_data.pop("lang", None)
        validated_data.pop("word", None)
        return super().update(instance, validated_data)


class DefinitionHistorySerializer(serializers.ModelSerializer):
    history_user = serializers.SlugRelatedField(
        queryset=User.objects.all(),
        slug_field="username",
        required=False,
        help_text="The username of the user who made the change.",
    )

    class Meta:
        model = Definition.history.model
        fields = ["history_id", "description", "history_user", "history_date"]
