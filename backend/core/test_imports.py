import json
from contextlib import redirect_stdout
from io import StringIO

from django.test import TestCase

from dictionary.models import Definition, PartOfSpeech
from dictionary.utils import process_dictionary_json
from languages.models import Language
from phrases.models import Translation
from phrases.utils import process_phrasebook_json
from users.models import User


class ImportLanguageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("user", "user@example.com")
        Language.objects.create(code="eng", name="English")
        Language.objects.create(code="tgl", name="Tagalog")
        PartOfSpeech.objects.create(abbr="adj", name="Adjective")

    def run_import(self, process, entry):
        with redirect_stdout(StringIO()):
            process(json.dumps([entry]), self.user)

    def import_translation(self, **translation):
        self.run_import(
            process_phrasebook_json,
            {"phrase": "Hello", "lang": "eng", "translations": [translation]},
        )

    def import_definition(self, **definition):
        self.run_import(
            process_dictionary_json,
            {
                "word": "kind",
                "lang": "eng",
                "definitions": [{"description": "mabait", "pos": "adj", **definition}],
            },
        )

    def test_translation_keeps_its_own_language(self):
        self.import_translation(content="Kumusta", lang="tgl")
        self.assertEqual(Translation.objects.get().lang.code, "tgl")

    def test_definition_keeps_its_own_language(self):
        self.import_definition(lang="tgl")
        self.assertEqual(Definition.objects.get().lang.code, "tgl")

    def test_items_without_a_valid_language_are_skipped(self):
        self.import_translation(content="Kumusta")
        self.import_translation(content="Kumusta", lang="xxx")
        self.import_definition()
        self.assertFalse(Translation.objects.exists())
        self.assertFalse(Definition.objects.exists())
