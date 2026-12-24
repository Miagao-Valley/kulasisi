from rest_framework.test import APITestCase

from dictionary.models import Word
from languages.models import Language
from users.models import User

from .models import WordleGame

URL = "/games/wordle/eng/5/"


class SolutionTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("user", "user@example.com")
        self.eng = Language.objects.create(code="eng", name="English")
        for word in ("hello", "world", "eagle", "goose", "robin", "raven", "crane"):
            Word.objects.create(word=word, lang=self.eng, contributor=self.user)
        self.game = WordleGame.objects.create(
            player=self.user, lang=self.eng, solution="HELLO"
        )
        self.client.force_authenticate(self.user)

    def guess(self, word):
        return self.client.post(URL, {"guess": word}, format="json").data["game"]

    def test_solution_is_hidden_while_playing(self):
        self.assertIsNone(self.client.get(URL).data["solution"])
        game = self.guess("world")
        self.assertEqual(game["game_status"], "playing")
        self.assertIsNone(game["solution"])

    def test_solution_is_shown_after_winning(self):
        game = self.guess("hello")
        self.assertEqual(game["game_status"], "win")
        self.assertEqual(game["solution"], "HELLO")
        self.assertEqual(game["guess_statuses"], [["correct"] * 5])

    def test_solution_is_shown_after_losing(self):
        for word in ("world", "eagle", "goose", "robin", "raven"):
            self.assertIsNone(self.guess(word)["solution"])
        game = self.guess("crane")
        self.assertEqual(game["game_status"], "lose")
        self.assertEqual(game["solution"], "HELLO")

    def test_guess_statuses(self):
        self.guess("world")
        self.assertEqual(
            self.client.get(URL).data["guess_statuses"],
            [["absent", "present", "absent", "correct", "absent"]],
        )
