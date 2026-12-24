from rest_framework.test import APITestCase

from .models import User
from .serializers import UserSerializer

PRIVATE_FIELDS = {"email", "phone_number", "date_of_birth", "last_login"}


class UserPrivacyTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            "owner",
            "owner@example.com",
            phone_number="09170000000",
            date_of_birth="2000-01-01",
        )
        self.other = User.objects.create_user("other", "other@example.com")

    def assert_private(self, data):
        self.assertEqual(PRIVATE_FIELDS & set(data), set())
        self.assertIn("username", data)

    def test_anonymous_cannot_see_private_fields(self):
        self.assert_private(self.client.get("/users/owner/").data)
        for user in self.client.get("/users/").data["results"]:
            self.assert_private(user)

    def test_other_user_cannot_see_private_fields(self):
        self.client.force_authenticate(self.other)
        self.assert_private(self.client.get("/users/owner/").data)

    def test_user_sees_own_private_fields(self):
        self.client.force_authenticate(self.owner)
        data = self.client.get("/users/owner/").data
        self.assertEqual(data["email"], "owner@example.com")
        self.assertEqual(data["phone_number"], "09170000000")
        self.assertEqual(data["date_of_birth"], "2000-01-01")

    def test_list_shows_private_fields_only_for_self(self):
        self.client.force_authenticate(self.owner)
        users = {u["username"]: u for u in self.client.get("/users/").data["results"]}
        self.assertIn("email", users["owner"])
        self.assert_private(users["other"])

    def test_private_without_request_context(self):
        self.assert_private(UserSerializer(self.owner).data)
