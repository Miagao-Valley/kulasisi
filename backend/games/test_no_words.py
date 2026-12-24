from importlib import import_module

from django.apps import apps
from rest_framework.test import APITestCase

from dictionary.models import Word
from languages.models import Language
from users.models import User

from .models import WordleGame


class NoWordsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("user", "user@example.com")
        self.eng = Language.objects.create(code="eng", name="English")
        self.client.force_authenticate(self.user)

    def add_word(self, word):
        Word.objects.create(word=word, lang=self.eng, contributor=self.user)

    def test_no_words(self):
        for _ in range(2):
            response = self.client.get("/games/wordle/eng/5/")
            self.assertEqual(response.status_code, 404)
            self.assertIn("message", response.data)
        self.assertFalse(WordleGame.objects.exists())

    def test_game_starts_once_a_word_is_added(self):
        self.client.get("/games/wordle/eng/5/")
        self.add_word("hello")
        first = self.client.get("/games/wordle/eng/5/")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(WordleGame.objects.get().solution, "HELLO")
        again = self.client.get("/games/wordle/eng/5/")
        self.assertEqual(again.data["id"], first.data["id"])

    def test_words_that_cannot_be_typed_are_not_used(self):
        for word in ("a-b-c", "a b c", "abc12", "niñas"):
            self.add_word(word)
        self.assertEqual(self.client.get("/games/wordle/eng/5/").status_code, 404)

    def test_length_out_of_range(self):
        self.add_word("ab")
        self.add_word("dictionary")
        for length in (0, 2, 8, 10):
            with self.subTest(length=length):
                response = self.client.get(f"/games/wordle/eng/{length}/")
                self.assertEqual(response.status_code, 400)
        self.assertFalse(WordleGame.objects.exists())

    def test_migration_removes_games_without_a_solution(self):
        WordleGame.objects.create(player=self.user, lang=self.eng, solution="")
        kept = WordleGame.objects.create(
            player=self.user, lang=self.eng, solution="HELLO"
        )
        migration = import_module("games.migrations.0002_delete_games_without_solution")
        migration.delete_games_without_solution(apps, None)
        self.assertEqual(WordleGame.objects.get(), kept)
