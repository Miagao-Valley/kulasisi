from typing import Literal

from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import WordleGame
from dictionary.models import Language

User = get_user_model()


class WordleGameSerializer(serializers.ModelSerializer):
    lang = serializers.SlugRelatedField(
        queryset=Language.objects.all(), slug_field="code"
    )
    player = serializers.SlugRelatedField(
        queryset=User.objects.all(), slug_field="username"
    )

    solution = serializers.SerializerMethodField(
        help_text="The solution, once the game is over."
    )
    guess_statuses = serializers.SerializerMethodField(
        help_text="The status of each letter of each guess."
    )

    class Meta:
        model = WordleGame
        fields = [
            "id",
            "player",
            "lang",
            "word_length",
            "max_guesses",
            "solution",
            "guesses",
            "guess_statuses",
            "game_status",
            "date_start",
            "date_end",
        ]

    def get_solution(self, obj: WordleGame) -> str | None:
        return None if obj.game_status == "playing" else obj.solution

    def get_guess_statuses(
        self, obj: WordleGame
    ) -> list[list[Literal["correct", "present", "absent"]]]:
        return [obj.get_letter_statuses(guess) for guess in obj.guesses]


class WordleGuessSerializer(serializers.Serializer):
    guess = serializers.CharField(
        min_length=3, max_length=7, required=True, write_only=True
    )
    game = WordleGameSerializer(read_only=True)


class WordleGameStatsSerializer(serializers.Serializer):
    total_games = serializers.IntegerField()
    games_won = serializers.IntegerField()
    games_lost = serializers.IntegerField()
    win_rate = serializers.FloatField()


class WordleGameStatsQuerySerializer(serializers.Serializer):
    lang = serializers.CharField(
        required=False, help_text="Only count games in this language."
    )
    word_length = serializers.IntegerField(
        required=False, help_text="Only count games with words of this length."
    )
