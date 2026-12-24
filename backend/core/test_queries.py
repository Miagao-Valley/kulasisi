from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APITestCase

from core.models import Vote
from dictionary.models import Definition, PartOfSpeech, Word
from languages.models import Language, LanguageProficiency
from phrases.models import Category, Phrase, Translation
from users.models import User


class ListTests(APITestCase):
    def setUp(self):
        ContentType.objects.clear_cache()
        self.langs = [
            Language.objects.create(code=code, name=code)
            for code in ("eng", "tgl", "hil")
        ]
        self.eng, self.tgl, self.hil = self.langs
        self.noun = PartOfSpeech.objects.create(abbr="n", name="Noun")
        self.category = Category.objects.create(name="Greetings")
        self.reader = User.objects.create_user("reader", "reader@example.com")
        LanguageProficiency.objects.create(user=self.reader, lang=self.eng, level=3)

    def vote(self, entry, value, user=None):
        Vote.objects.create(user=user or self.reader, content_object=entry, value=value)

    def add_entries(self, start, stop):
        for i in range(start, stop):
            user = User.objects.create_user(f"user{i}", f"user{i}@example.com")
            LanguageProficiency.objects.create(user=user, lang=self.tgl, level=5)
            Language.objects.create(code=f"x{i}", name=f"Language {i}")
            phrase = Phrase.objects.create(
                content=f"phrase{i}", lang=self.eng, contributor=user
            )
            phrase.categories.add(self.category)
            word = Word.objects.create(word=f"word{i}", lang=self.eng, contributor=user)
            self.vote(phrase, 1)
            self.vote(word, 1)
            for lang in (self.tgl, self.hil):
                translation = Translation.objects.create(
                    phrase=phrase, content=f"t{i}", lang=lang, contributor=user
                )
                definition = Definition.objects.create(
                    word=word,
                    lang=lang,
                    description=f"d{i}",
                    contributor=user,
                    pos=self.noun,
                )
                definition.synonyms.add(word)
                self.vote(translation, 1)
                self.vote(definition, 1)

    def count_queries(self, url):
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return len(queries)


class QueryCountTests(ListTests):
    URLS = [
        "/phrases/",
        "/phrases/translations/",
        "/dictionary/",
        "/dictionary/definitions/",
        "/users/",
        "/languages/",
        "/core/home-feed/",
    ]

    def test_query_count_does_not_grow_with_items(self):
        for user in (None, self.reader):
            self.client.force_authenticate(user)
            self.add_entries(*((0, 2) if user is None else (12, 14)))
            before = {url: self.count_queries(url) for url in self.URLS}
            self.add_entries(*((2, 12) if user is None else (14, 24)))
            for url in self.URLS:
                with self.subTest(url=url, user=user):
                    after = self.count_queries(url)
                    self.assertEqual(after, before[url])
                    self.assertLessEqual(after, 20)


class ListContentTests(ListTests):
    def results(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return response.data["results"]

    def test_phrase_fields(self):
        self.add_entries(0, 2)
        phrase = Phrase.objects.get(content="phrase0")
        better = Translation.objects.create(
            phrase=phrase, content="better", lang=self.tgl, contributor=self.reader
        )
        for name in ("user0", "user1"):
            self.vote(better, 1, User.objects.get(username=name))
        self.vote(phrase, -1, User.objects.get(username="user1"))

        self.client.force_authenticate(self.reader)
        data = {p["content"]: p for p in self.results("/phrases/")}["phrase0"]
        self.assertEqual(data["vote_count"], 0)
        self.assertEqual(data["user_vote"], 1)
        self.assertEqual(data["translation_count"], 3)
        self.assertEqual(list(data["best_translations"].items()), [("tgl", "better"), ("hil", "t0")])
        self.assertEqual(data["categories"], ["Greetings"])
        user = User.objects.get(username="user0")
        self.assertEqual(data["contributor_reputation"], user.get_reputation())
        self.assertEqual(data, self.client.get(f"/phrases/{phrase.pk}/").data)

    def test_word_and_definition_fields(self):
        self.add_entries(0, 2)
        self.client.force_authenticate(self.reader)
        data = {w["word"]: w for w in self.results("/dictionary/")}["word0"]
        self.assertEqual(data["parts_of_speech"], ["n", "n"])
        self.assertEqual(data["definition_count"], 2)
        self.assertEqual(data["best_definitions"], {"tgl": "d0", "hil": "d0"})
        self.assertEqual(data["vote_count"], 1)
        self.assertEqual(data, self.client.get("/dictionary/eng/word0/").data)

        for definition in self.results("/dictionary/definitions/"):
            detail = self.client.get(f"/dictionary/definitions/{definition['id']}/").data
            self.assertEqual(definition, detail)
            self.assertEqual(definition["vote_count"], 1)

    def test_word_is_listed_once_when_filtering_by_part_of_speech(self):
        self.add_entries(0, 1)
        words = self.results("/dictionary/?definitions__pos__abbr=n&ordering=-vote_count")
        self.assertEqual([w["word"] for w in words], ["word0"])
        response = self.client.get("/dictionary/?definitions__pos__abbr=n&wordlist=true")
        self.assertEqual(response.data, ["word0"])

    def test_sorting_by_votes_ignores_number_of_translations(self):
        self.add_entries(0, 2)
        popular = Phrase.objects.get(content="phrase1")
        Translation.objects.filter(phrase=popular).delete()
        self.vote(popular, 1, User.objects.get(username="user0"))
        phrases = self.results("/phrases/?ordering=-vote_count")
        self.assertEqual([p["content"] for p in phrases], ["phrase1", "phrase0"])

    def test_user_stats(self):
        self.add_entries(0, 2)
        users = {u["username"]: u for u in self.results("/users/")}
        expected = {
            "phrase_count": 1,
            "translation_count": 2,
            "word_count": 1,
            "definition_count": 2,
            "vote_count": 0,
            "reputation": 63,
        }
        for field, value in expected.items():
            self.assertEqual(users["user0"][field], value, field)
        self.assertEqual(users["reader"]["vote_count"], 12)
        self.assertEqual(users["user0"], self.client.get("/users/user0/").data)

    def test_language_stats(self):
        self.add_entries(0, 2)
        langs = {l["code"]: l for l in self.results("/languages/")}
        self.assertEqual(langs["eng"]["phrase_count"], 2)
        self.assertEqual(langs["eng"]["word_count"], 2)
        self.assertEqual(langs["eng"]["user_count"], 1)
        self.assertEqual(langs["tgl"]["translation_count"], 2)
        self.assertEqual(langs["tgl"]["definition_count"], 2)
        self.assertEqual(
            langs["tgl"]["users_by_proficiency"], {1: 0, 2: 0, 3: 0, 4: 0, 5: 2}
        )
        self.assertEqual(langs["tgl"], self.client.get("/languages/tgl/").data)
        ordered = self.results("/languages/?ordering=-avg_proficiency")
        self.assertEqual([l["code"] for l in ordered[:2]], ["tgl", "eng"])


class HomeFeedTests(ListTests):
    def add(self, name, lang, hours_ago=0, votes=0, word=False):
        if word:
            entry = Word.objects.create(word=name, lang=lang, contributor=self.reader)
        else:
            entry = Phrase.objects.create(
                content=name, lang=lang, contributor=self.reader
            )
        type(entry).objects.filter(pk=entry.pk).update(
            created_at=timezone.now() - timedelta(hours=hours_ago)
        )
        for i in range(abs(votes)):
            voter, _ = User.objects.get_or_create(
                username=f"voter{i}", email=f"voter{i}@example.com"
            )
            self.vote(entry, 1 if votes > 0 else -1, voter)

    def feed(self, query=""):
        return self.client.get(f"/core/home-feed/{query}").data

    def names(self, query=""):
        return [e.get("content") or e["word"] for e in self.feed(query)["results"]]

    def test_order_by_age_and_votes(self):
        # Ten net votes are worth 12.5 hours.
        self.add("old", self.eng, hours_ago=20)
        self.add("popular", self.eng, hours_ago=8, votes=10, word=True)
        self.add("new", self.eng, word=True)
        self.add("disliked", self.eng, votes=-10)
        self.assertEqual(self.names(), ["popular", "new", "disliked", "old"])

    def test_user_languages_come_first(self):
        self.add("english", self.eng, hours_ago=5)
        self.add("tagalog", self.tgl)
        self.assertEqual(self.names(), ["tagalog", "english"])
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.names(), ["english", "tagalog"])

    def test_pagination(self):
        for i in range(5):
            self.add(f"e{i}", self.eng, hours_ago=i, word=i % 2 == 0)
        page = self.feed("?limit=2&offset=2")
        self.assertEqual(self.names("?limit=2&offset=2"), ["e2", "e3"])
        self.assertEqual(page["pagination"]["count"], 5)
        self.assertEqual(page["pagination"]["num_pages"], 3)

    def test_empty_feed(self):
        self.assertEqual(self.feed()["results"], [])
