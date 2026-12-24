from rest_framework.test import APITestCase

from .models import User

PASSWORD = "Str0ngpass!9"


class ProfilePasswordTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("user", "user@example.com", PASSWORD)
        self.client.force_authenticate(self.user)

    def test_profile_update_rejects_password(self):
        response = self.client.patch(
            "/users/user/update/",
            {"password": "An0therpass!77", "bio": "hi"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))
        self.assertIsNone(self.user.bio)

    def test_profile_update_without_password_keeps_it(self):
        response = self.client.patch(
            "/users/user/update/", {"bio": "hi"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.bio, "hi")
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_full_update_does_not_require_password(self):
        response = self.client.put(
            "/users/user/update/",
            {
                "username": "user",
                "email": "user@example.com",
                "first_name": "A",
                "last_name": "B",
                "date_of_birth": "2000-01-01",
                "location": "Miagao",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)

    def test_change_password_endpoint_hashes_password(self):
        response = self.client.post(
            "/users/user/change-password/",
            {"current_password": PASSWORD, "new_password": "An0therpass!77"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("An0therpass!77"))

    def test_registration_requires_and_hashes_password(self):
        self.client.force_authenticate(None)
        data = {
            "username": "new",
            "email": "new@example.com",
            "first_name": "A",
            "last_name": "B",
            "date_of_birth": "2000-01-01",
            "location": "Miagao",
        }
        response = self.client.post("/register/", data, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)

        response = self.client.post(
            "/register/", {**data, "password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(User.objects.get(username="new").check_password(PASSWORD))
