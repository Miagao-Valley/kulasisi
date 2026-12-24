from django.db.models.functions import Length
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from dictionary.models import Word
from languages.models import Language
from django.contrib.auth import get_user_model
import random

from .models import MAX_WORD_LENGTH, MIN_WORD_LENGTH, WordleGame
from .serializers import (
    WordleGameSerializer,
    WordleGuessSerializer,
    WordleGameStatsSerializer,
    WordleGameStatsQuerySerializer,
)

User = get_user_model()


def get_random_solution(lang, word_length):
    """Picks a word that can be typed on the game's keyboard, or None if there is none."""
    words = (
        Word.objects.filter(lang=lang, word__iregex=r"^[a-z]+$")
        .annotate(word_len=Length("word"))
        .filter(word_len=word_length)
        .values_list("word", flat=True)
    )

    return random.choice(words).upper() if words else None


class WordleGameView(GenericAPIView):
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return WordleGuessSerializer
        return WordleGameSerializer

    def get(self, request, lang_code, word_length):
        lang = get_object_or_404(Language, code=lang_code)

        if not MIN_WORD_LENGTH <= word_length <= MAX_WORD_LENGTH:
            return Response(
                {
                    "message": f"Words must have {MIN_WORD_LENGTH} to {MAX_WORD_LENGTH} letters."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        game = WordleGame.objects.filter(
            player=request.user,
            lang=lang,
            word_length=word_length,
            game_status="playing",
        ).first()

        if game is None:
            solution = get_random_solution(lang, word_length)
            if solution is None:
                return Response(
                    {
                        "message": f"There are no {word_length}-letter words in {lang.name} yet. Try another length or language."
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )
            game = WordleGame.objects.create(
                player=request.user,
                lang=lang,
                word_length=word_length,
                solution=solution,
            )

        serializer = self.get_serializer(game)
        return Response(serializer.data)

    def post(self, request, lang_code, word_length):
        lang = get_object_or_404(Language, code=lang_code)
        game = get_object_or_404(
            WordleGame,
            player=request.user,
            lang=lang,
            word_length=word_length,
            game_status="playing",
        )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            game.make_guess(serializer.validated_data["guess"])
        except ValueError as e:
            return Response({"message": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {"game": WordleGameSerializer(game).data}, status=status.HTTP_200_OK
        )


class WordleGameStatsView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = WordleGameStatsSerializer

    @extend_schema(parameters=[WordleGameStatsQuerySerializer])
    def get(self, request):
        query = WordleGameStatsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        lang_code = query.validated_data.get("lang")
        word_length = query.validated_data.get("word_length")

        games = WordleGame.objects.filter(player=request.user)

        if lang_code:
            games = games.filter(lang__code=lang_code)

        if word_length:
            games = games.filter(word_length=word_length)

        games_won = games.filter(game_status="win").count()
        games_lost = games.filter(game_status="lose").count()
        games_played = games_won + games_lost
        win_rate = round(games_won / games_played, 2) if games_played else 0.0

        stats = {
            "total_games": games_played,
            "games_won": games_won,
            "games_lost": games_lost,
            "win_rate": win_rate,
        }

        serializer = self.serializer_class(stats)
        return Response(serializer.data)
