from unittest.mock import patch

from django.db import IntegrityError
from rest_framework.test import APITransactionTestCase

from languages.models import Language, LanguageProficiency

from .models import User

DUPLICATES = [{"lang": "eng", "level": 1}, {"lang": "eng", "level": 2}]


class LanguageProficiencyTests(APITransactionTestCase):
    def setUp(self):
        self.eng = Language.objects.create(code="eng", name="English")
        Language.objects.create(code="tgl", name="Tagalog")
        self.user = User.objects.create_user("user", "user@example.com", bio="old")
        LanguageProficiency.objects.create(user=self.user, lang=self.eng, level=1)
        self.client.force_authenticate(self.user)

    def update(self, **data):
        return self.client.patch("/users/user/update/", data, format="json")

    def register(self, languages):
        self.client.force_authenticate(None)
        data = {
            "username": "new",
            "password": "Str0ngpass!9",
            "email": "new@example.com",
            "first_name": "New",
            "last_name": "User",
            "date_of_birth": "2000-01-01",
            "location": "Miagao",
            "language_proficiencies": languages,
        }
        return self.client.post("/register/", data, format="json")

    def languages(self):
        return list(self.user.language_proficiencies.values_list("lang__code", "level"))

    def test_empty_list_clears_languages(self):
        response = self.update(language_proficiencies=[])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["language_proficiencies"], [])
        self.assertEqual(self.languages(), [])

    def test_missing_list_keeps_languages(self):
        self.assertEqual(self.update(bio="new").status_code, 200)
        self.assertEqual(self.languages(), [("eng", 1)])

    def test_list_replaces_languages(self):
        response = self.update(language_proficiencies=[{"lang": "tgl", "level": 5}])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.languages(), [("tgl", 5)])

    def test_duplicates_are_rejected_on_update(self):
        response = self.update(bio="new", language_proficiencies=DUPLICATES)
        self.assertEqual(response.status_code, 400)
        self.assertIn("language_proficiencies", response.data)
        self.user.refresh_from_db()
        self.assertEqual(self.user.bio, "old")
        self.assertEqual(self.languages(), [("eng", 1)])

    def test_duplicates_are_rejected_on_registration(self):
        self.assertEqual(self.register(DUPLICATES).status_code, 400)
        self.assertFalse(User.objects.filter(username="new").exists())

    def test_registration_with_languages(self):
        self.assertEqual(self.register([{"lang": "tgl", "level": 5}]).status_code, 201)
        user = User.objects.get(username="new")
        self.assertEqual(user.language_proficiencies.get().lang.code, "tgl")

    def test_nothing_is_saved_if_languages_fail(self):
        self.client.raise_request_exception = False
        languages = [{"lang": "tgl", "level": 5}]
        with patch.object(
            LanguageProficiency.objects, "create", side_effect=IntegrityError
        ):
            self.assertEqual(
                self.update(bio="new", language_proficiencies=languages).status_code,
                500,
            )
            self.assertEqual(self.register(languages).status_code, 500)
        self.user.refresh_from_db()
        self.assertEqual(self.user.bio, "old")
        self.assertEqual(self.languages(), [("eng", 1)])
        self.assertFalse(User.objects.filter(username="new").exists())
