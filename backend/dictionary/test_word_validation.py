import json
from contextlib import redirect_stdout
from io import StringIO
from urllib.parse import quote

from rest_framework.test import APITestCase

from languages.models import Language
from users.models import User

from .models import Word
from .utils import process_dictionary_json


class WordValidationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("user", "user@example.com")
        Language.objects.create(code="fil", name="Filipino")
        self.client.force_authenticate(self.user)

    def add(self, word):
        return self.client.post(
            "/dictionary/", {"word": word, "lang": "fil"}, format="json"
        )

    def test_valid_words_can_be_added_and_opened(self):
        for word in (
            "bahay",
            "araw-araw",
            "piña",
            "batà",
            "di'",
            "ma’am",
            "ng̃a",
            "maayong aga",
            "word_2",
        ):
            with self.subTest(word=word):
                response = self.add(word)
                self.assertEqual(response.status_code, 201)
                url = f"/dictionary/fil/{quote(response.data['word'])}/"
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_invalid_words_are_rejected(self):
        for word in ("and/or", "<b>", "a?b", "a#b", "a%b", "a\\b", "a.b", "a\nb"):
            with self.subTest(word=word):
                response = self.add(word)
                self.assertEqual(response.status_code, 400)
                self.assertIn("word", response.data)
        self.assertFalse(Word.objects.exists())

    def test_same_word_in_another_unicode_form_is_a_duplicate(self):
        self.assertEqual(self.add("pin\u0303a").data["word"], "pi\u00f1a")
        self.assertEqual(self.add("pi\u00f1a").status_code, 400)

    def test_import_skips_invalid_words(self):
        entries = [{"word": w, "lang": "fil"} for w in ("and/or", "pin\u0303a")]
        with redirect_stdout(StringIO()):
            process_dictionary_json(json.dumps(entries), self.user)
        self.assertEqual(Word.objects.get().word, "pi\u00f1a")
