from rest_framework.test import APITestCase

from .models import User

OLD = "Str0ngpass!9"
NEW = "N3wpassword!77"


class PasswordChangeSessionTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("user", "user@example.com", OLD)

    def log_in(self, password=OLD):
        data = {"username": "user", "password": password}
        return self.client.post("/token/", data, format="json").data

    def refresh(self, token):
        return self.client.post("/token/refresh/", {"refresh": token}, format="json")

    def get_private(self, token):
        return self.client.get(
            "/games/wordle/stats/", HTTP_AUTHORIZATION=f"Bearer {token}"
        )

    def change_password(self, token):
        return self.client.post(
            "/users/user/change-password/",
            {"current_password": OLD, "new_password": NEW},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

    def test_tokens_work_before_a_password_change(self):
        tokens = self.log_in()
        self.assertEqual(self.get_private(tokens["access"]).status_code, 200)
        access = self.refresh(tokens["refresh"]).data["access"]
        self.assertEqual(self.get_private(access).status_code, 200)

    def test_other_sessions_end(self):
        other, current = self.log_in(), self.log_in()
        self.assertEqual(self.change_password(current["access"]).status_code, 200)

        for tokens in (other, current):
            self.assertEqual(self.get_private(tokens["access"]).status_code, 401)
            self.assertEqual(self.refresh(tokens["refresh"]).status_code, 401)

    def test_current_session_continues_with_new_tokens(self):
        tokens = self.change_password(self.log_in()["access"]).data
        self.assertEqual(self.get_private(tokens["access"]).status_code, 200)
        access = self.refresh(tokens["refresh"]).data["access"]
        self.assertEqual(self.get_private(access).status_code, 200)

    def test_failed_change_keeps_sessions(self):
        tokens = self.log_in()
        response = self.client.post(
            "/users/user/change-password/",
            {"current_password": "wrong", "new_password": NEW},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {tokens['access']}",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.refresh(tokens["refresh"]).status_code, 200)

    def test_refresh_fails_for_a_deleted_user(self):
        tokens = self.log_in()
        self.user.delete()
        self.assertEqual(self.refresh(tokens["refresh"]).status_code, 401)
