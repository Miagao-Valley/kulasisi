from rest_framework.test import APITestCase

from dictionary.models import Definition, PartOfSpeech, Word
from languages.models import Language
from phrases.models import Category, Phrase, Translation
from users.models import User


class EntryPermissionTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "owner@example.com")
        self.other = User.objects.create_user("other", "other@example.com")
        self.staff = User.objects.create_user(
            "staff", "staff@example.com", is_staff=True
        )
        eng = Language.objects.create(code="eng", name="English")
        fil = Language.objects.create(code="fil", name="Filipino")

        phrase = Phrase.objects.create(
            content="hello", lang=eng, contributor=self.owner
        )
        translation = Translation.objects.create(
            phrase=phrase, content="kumusta", lang=fil, contributor=self.owner
        )
        word = Word.objects.create(word="big", lang=eng, contributor=self.owner)
        definition = Definition.objects.create(
            word=word, lang=eng, description="large", contributor=self.owner
        )

        # Children come before parents so that deletes don't cascade.
        self.entries = [
            (translation, f"/phrases/translations/{translation.pk}/"),
            (phrase, f"/phrases/{phrase.pk}/"),
            (definition, f"/dictionary/definitions/{definition.pk}/"),
            (word, "/dictionary/eng/big/"),
        ]

        Category.objects.create(name="Greetings")
        PartOfSpeech.objects.create(abbr="n", name="Noun")
        self.taxonomies = [
            ("/phrases/categories/", "Greetings/", {"name": "New"}),
            ("/dictionary/parts-of-speech/", "n/", {"abbr": "v", "name": "Verb"}),
        ]

    def test_anyone_can_read_entries(self):
        for _, url in self.entries:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_non_contributor_cannot_change_entries(self):
        self.client.force_authenticate(self.other)
        for entry, url in self.entries:
            with self.subTest(url=url):
                response = self.client.patch(url, {"source_title": "x"}, format="json")
                self.assertEqual(response.status_code, 403)
                self.assertEqual(self.client.delete(url).status_code, 403)
                self.assertTrue(type(entry).objects.filter(pk=entry.pk).exists())

    def test_contributor_and_staff_can_change_entries(self):
        for user in (self.owner, self.staff):
            self.client.force_authenticate(user)
            for _, url in self.entries:
                with self.subTest(user=user.username, url=url):
                    response = self.client.patch(
                        url, {"source_title": user.username}, format="json"
                    )
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.data["source_title"], user.username)

    def test_contributor_can_delete_entries(self):
        self.client.force_authenticate(self.owner)
        for _, url in self.entries:
            with self.subTest(url=url):
                self.assertEqual(self.client.delete(url).status_code, 204)

    def test_contributor_cannot_be_reassigned(self):
        self.client.force_authenticate(self.owner)
        for entry, url in self.entries:
            with self.subTest(url=url):
                response = self.client.patch(
                    url, {"contributor": "other"}, format="json"
                )
                self.assertEqual(response.status_code, 200)
                entry.refresh_from_db()
                self.assertEqual(entry.contributor, self.owner)

    def test_create_uses_requesting_user_as_contributor(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            "/phrases/",
            {"content": "new", "lang": "eng", "contributor": "owner"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["contributor"], "other")

    def test_only_staff_can_change_categories_and_parts_of_speech(self):
        self.client.force_authenticate(self.other)
        for url, item, data in self.taxonomies:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
                self.assertEqual(
                    self.client.post(url, data, format="json").status_code, 403
                )
                self.assertEqual(self.client.delete(url + item).status_code, 403)

        self.client.force_authenticate(self.staff)
        for url, item, data in self.taxonomies:
            with self.subTest(url=url, user="staff"):
                self.assertEqual(
                    self.client.post(url, data, format="json").status_code, 201
                )
                self.assertEqual(self.client.delete(url + item).status_code, 204)
