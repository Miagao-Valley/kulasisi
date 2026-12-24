from rest_framework.test import APITestCase

from languages.models import Language
from users.models import User

from .models import WordleGame


class StatsTests(APITestCase):
    def setUp(self):
        user = User.objects.create_user("user", "user@example.com")
        eng = Language.objects.create(code="eng", name="English")
        tgl = Language.objects.create(code="tgl", name="Tagalog")
        for lang, solution, status in (
            (eng, "HELLO", "win"),
            (eng, "WORLD", "lose"),
            (eng, "GAME", "win"),
            (tgl, "ARAW", "win"),
        ):
            WordleGame.objects.create(
                player=user,
                lang=lang,
                word_length=len(solution),
                solution=solution,
                game_status=status,
            )
        self.client.force_authenticate(user)

    def total(self, query=""):
        response = self.client.get(f"/games/wordle/stats/{query}")
        self.assertEqual(response.status_code, 200)
        return response.data["total_games"]

    def test_filters(self):
        self.assertEqual(self.total(), 4)
        self.assertEqual(self.total("?word_length=5"), 2)
        self.assertEqual(self.total("?word_length=4"), 2)
        self.assertEqual(self.total("?lang=eng&word_length=4"), 1)
        self.assertEqual(self.total("?word_length=7"), 0)

    def test_invalid_length_is_rejected(self):
        response = self.client.get("/games/wordle/stats/?word_length=x")
        self.assertEqual(response.status_code, 400)
        self.assertIn("word_length", response.data)
