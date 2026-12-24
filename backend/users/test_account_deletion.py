from rest_framework.test import APITestCase

from core.models import Vote
from games.models import WordleGame
from languages.models import Language, LanguageProficiency
from phrases.models import Phrase

from .models import User

PASSWORD = "Str0ngpass!9"


class AccountDeletionTests(APITestCase):
    def setUp(self):
        self.eng = Language.objects.create(code="eng", name="English")
        self.user = User.objects.create_user(
            "owner",
            "owner@example.com",
            PASSWORD,
            first_name="Ana",
            last_name="Cruz",
            phone_number="09170000000",
            date_of_birth="2000-01-01",
            location="Miagao",
            gender="F",
            bio="hi",
            website="https://example.com",
            is_staff=True,
        )
        self.other = User.objects.create_user("other", "other@example.com", PASSWORD)
        LanguageProficiency.objects.create(user=self.user, lang=self.eng, level=5)
        WordleGame.objects.create(player=self.user, lang=self.eng, solution="HELLO")

    def add_phrase(self):
        return Phrase.objects.create(
            content="hello", lang=self.eng, contributor=self.user
        )

    def log_in(self):
        return self.client.post(
            "/token/", {"username": "owner", "password": PASSWORD}, format="json"
        )

    def delete_account(self, password=PASSWORD):
        return self.client.delete(
            "/users/owner/delete/",
            {"username": "owner", "password": password},
            format="json",
        )

    def test_user_without_contributions_is_deleted(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.delete_account().status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())

    def test_user_with_contributions_is_anonymized(self):
        phrase = self.add_phrase()
        vote_target = Phrase.objects.create(
            content="other", lang=self.eng, contributor=self.other
        )
        Vote.objects.create(user=self.user, content_object=vote_target, value=1)

        self.client.force_authenticate(self.user)
        self.assertEqual(self.delete_account().status_code, 204)

        phrase.refresh_from_db()
        user = phrase.contributor
        self.assertEqual(user.pk, self.user.pk)
        personal = " ".join(str(v) for v in User.objects.filter(pk=user.pk).values()[0].values())
        for value in ("owner", "Ana", "Cruz", "0917", "2000-01-01", "Miagao", "example.com"):
            self.assertNotIn(value, personal)
        self.assertIsNone(user.gender)
        self.assertIsNone(user.bio)
        self.assertFalse(user.is_active or user.is_staff or user.is_superuser)
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.language_proficiencies.exists())
        self.assertFalse(user.wordle_games.exists())
        self.assertEqual(vote_target.votes.count(), 1)

    def test_anonymized_account_is_locked_out(self):
        self.add_phrase()
        tokens = self.log_in().data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.delete_account().status_code, 204)

        self.assertEqual(self.client.get("/games/wordle/stats/").status_code, 401)
        self.client.credentials()
        self.assertEqual(self.log_in().status_code, 401)
        refresh = self.client.post(
            "/token/refresh/", {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(refresh.status_code, 401)

    def test_anonymized_account_is_hidden_from_users_list(self):
        phrase = self.add_phrase()
        self.client.force_authenticate(self.user)
        self.delete_account()
        self.client.force_authenticate(None)

        users = self.client.get("/users/").data["results"]
        self.assertEqual([u["username"] for u in users], ["other"])
        contributor = self.client.get(f"/phrases/{phrase.pk}/").data["contributor"]
        profile = self.client.get(f"/users/{contributor}/").data
        self.assertEqual(profile["first_name"], "Deleted")

    def test_username_and_email_can_be_reused(self):
        self.add_phrase()
        self.client.force_authenticate(self.user)
        self.delete_account()
        User.objects.create_user("owner", "owner@example.com", PASSWORD)

    def test_wrong_password_changes_nothing(self):
        self.add_phrase()
        self.client.force_authenticate(self.user)
        self.assertEqual(self.delete_account("wrong").status_code, 400)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "owner")
        self.assertTrue(self.user.is_active)
