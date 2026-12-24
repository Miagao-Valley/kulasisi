from rest_framework.test import APITestCase

from languages.models import Language
from users.models import User

from .models import Definition, Word


class DefinitionEditTests(APITestCase):
    def setUp(self):
        user = User.objects.create_user("user", "user@example.com")
        eng = Language.objects.create(code="eng", name="English")
        big, large, small, huge = (
            Word.objects.create(word=word, lang=eng, contributor=user)
            for word in ("big", "large", "small", "huge")
        )
        self.definition = Definition.objects.create(
            word=big, lang=eng, description="of great size", contributor=user
        )
        self.definition.synonyms.add(large)
        self.definition.antonyms.add(small)
        self.client.force_authenticate(user)

    def edit(self, method="patch", **data):
        url = f"/dictionary/definitions/{self.definition.pk}/"
        return getattr(self.client, method)(url, data, format="json")

    def add(self, **data):
        data = {
            "word": {"word": "big", "lang": "eng"},
            "lang": "eng",
            "description": "new",
            **data,
        }
        return self.client.post("/dictionary/definitions/", data, format="json")

    def assertRelated(self, synonyms, antonyms):
        for field, expected in (("synonyms", synonyms), ("antonyms", antonyms)):
            words = getattr(self.definition, field).values_list("word", flat=True)
            self.assertCountEqual(words, expected)

    def test_missing_fields_are_kept(self):
        self.assertEqual(self.edit(usage_note="note").status_code, 200)
        self.assertEqual(self.edit("put", description="new").status_code, 200)
        self.assertRelated(["large"], ["small"])

    def test_one_field_can_be_changed(self):
        self.assertEqual(self.edit(synonyms=["huge"]).status_code, 200)
        self.assertRelated(["huge"], ["small"])

    def test_empty_list_clears(self):
        self.assertEqual(self.edit(synonyms=[]).status_code, 200)
        self.assertRelated([], ["small"])

    def test_overlap_is_rejected(self):
        for data in (
            {"synonyms": ["huge"], "antonyms": ["huge"]},
            {"synonyms": ["small"]},
            {"antonyms": ["large"]},
        ):
            with self.subTest(data=data):
                self.assertEqual(self.edit(**data).status_code, 400)
        self.assertEqual(
            self.add(synonyms=["huge"], antonyms=["huge"]).status_code, 400
        )
        self.assertRelated(["large"], ["small"])

    def test_words_can_be_swapped(self):
        response = self.edit(synonyms=["small"], antonyms=["large"])
        self.assertEqual(response.status_code, 200)
        self.assertRelated(["small"], ["large"])

    def test_malformed_lists_are_rejected(self):
        for value in ("large", None, [1], [{"word": "large"}]):
            with self.subTest(value=value):
                self.assertEqual(self.edit(synonyms=value).status_code, 400)

    def test_add_definition(self):
        response = self.add(synonyms=["large", "large"])
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["synonyms"], ["large"])
        self.assertEqual(response.data["antonyms"], [])
