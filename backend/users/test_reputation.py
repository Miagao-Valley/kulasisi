from rest_framework.test import APITestCase

from core.models import Vote
from dictionary.models import Definition, Word
from languages.models import Language
from phrases.models import Phrase, Translation

from .models import User


class ReputationTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", "alice@example.com")
        self.carol = User.objects.create_user("carol", "carol@example.com")
        eng = Language.objects.create(code="eng", name="English")
        tgl = Language.objects.create(code="tgl", name="Tagalog")
        self.phrase = Phrase.objects.create(
            content="hello", lang=eng, contributor=self.alice
        )
        translation = Translation.objects.create(
            phrase=self.phrase, content="kumusta", lang=tgl, contributor=self.alice
        )
        word = Word.objects.create(word="big", lang=eng, contributor=self.alice)
        definition = Definition.objects.create(
            word=word, lang=eng, description="large", contributor=self.alice
        )
        self.entries = [
            (self.phrase, f"/phrases/{self.phrase.pk}/votes/"),
            (translation, f"/phrases/translations/{translation.pk}/votes/"),
            (word, "/dictionary/eng/big/votes/"),
            (definition, f"/dictionary/definitions/{definition.pk}/votes/"),
        ]

    def test_votes_count_for_the_contributor_not_the_voter(self):
        base = self.alice.get_reputation()
        for i, (entry, _) in enumerate(self.entries, start=1):
            Vote.objects.create(user=self.carol, content_object=entry, value=1)
            self.assertEqual(self.alice.get_reputation(), base + 10 * i)
        self.assertEqual(self.carol.get_reputation(), 0)

    def test_downvotes_and_unvotes(self):
        base = self.alice.get_reputation()
        bob = User.objects.create_user("bob", "bob@example.com")
        Vote.objects.create(user=self.carol, content_object=self.phrase, value=-1)
        Vote.objects.create(user=bob, content_object=self.phrase, value=0)
        self.assertEqual(self.alice.get_reputation(), base - 2)

    def test_users_list_matches_profile_and_sorts_by_reputation(self):
        for entry, _ in self.entries:
            Vote.objects.create(user=self.carol, content_object=entry, value=1)
        users = self.client.get("/users/?ordering=-reputation").data["results"]
        self.assertEqual([u["username"] for u in users], ["alice", "carol"])
        for user in users:
            profile = self.client.get(f"/users/{user['username']}/").data
            self.assertEqual(user["reputation"], profile["reputation"])

    def test_users_list_sorts_by_votes_received(self):
        # Carol casts many votes, which must not put her above Alice.
        dave = User.objects.create_user("dave", "dave@example.com")
        for i in range(5):
            phrase = Phrase.objects.create(
                content=f"p{i}", lang=self.phrase.lang, contributor=dave
            )
            Vote.objects.create(user=self.carol, content_object=phrase, value=-1)
        users = self.client.get("/users/?ordering=reputation").data["results"]
        self.assertEqual([u["username"] for u in users], ["dave", "carol", "alice"])

    def test_cannot_vote_on_own_entries(self):
        self.client.force_authenticate(self.alice)
        for _, url in self.entries:
            with self.subTest(url=url):
                response = self.client.post(url, {"value": 1}, format="json")
                self.assertEqual(response.status_code, 403)
        self.assertFalse(Vote.objects.exists())

    def test_can_change_vote_on_others_entries(self):
        self.client.force_authenticate(self.carol)
        for entry, url in self.entries:
            for value in (1, -1, 0):
                with self.subTest(url=url, value=value):
                    response = self.client.post(url, {"value": value}, format="json")
                    self.assertEqual(response.status_code, 201)
                    self.assertEqual(entry.votes.get().value, value)

    def test_voting_on_missing_entry_returns_404(self):
        self.client.force_authenticate(self.carol)
        response = self.client.post("/phrases/9999/votes/", {"value": 1}, format="json")
        self.assertEqual(response.status_code, 404)
