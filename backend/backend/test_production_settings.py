import json
import os
import subprocess
import sys
from unittest import TestCase

from django.conf import settings

SITE = "https://kulasisi.andrianllmm.dev"
PREVIEW = "https://kulasisi-git-fix-something-andrianllmm.vercel.app"

SCRIPT = """
import json, sys
import django
django.setup()
from django.conf import settings
from django.test import Client

# The admin page would otherwise need collected static files
settings.STORAGES = {
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
    }
}

host, origin = sys.argv[1:]
response = Client(HTTP_HOST=host).get(
    "/admin/login/", secure=True, HTTP_ORIGIN=origin
)
print(json.dumps({
    "status": response.status_code,
    "cors": response.headers.get("Access-Control-Allow-Origin"),
    "hsts": response.headers.get("Strict-Transport-Security"),
    "secure_cookie": bool(
        response.cookies.get("csrftoken") and response.cookies["csrftoken"]["secure"]
    ),
}))
"""


class ProductionSettingsTests(TestCase):
    def request(self, host="kulasisi.onrender.com", origin=SITE, **env):
        # Runs in another process, because settings depend on the environment.
        # Empty values also stop a local .env from filling them in.
        result = subprocess.run(
            [sys.executable, "-c", SCRIPT, host, origin],
            cwd=settings.BASE_DIR,
            env={
                **os.environ,
                "DJANGO_SETTINGS_MODULE": "backend.settings",
                "SECRET_KEY": "a-real-key",
                "DEBUG": "",
                "ALLOWED_HOSTS": "",
                "CORS_ALLOWED_ORIGINS": "",
                "RENDER_EXTERNAL_HOSTNAME": "",
                **env,
            },
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout.splitlines()[-1])

    def test_defaults(self):
        response = self.request()
        self.assertEqual(response["status"], 200)
        self.assertEqual(response["cors"], SITE)
        self.assertEqual(response["hsts"], "max-age=3600")
        self.assertTrue(response["secure_cookie"])

    def test_previews_are_allowed(self):
        self.assertEqual(self.request(origin=PREVIEW)["cors"], PREVIEW)

    def test_other_origins_are_not_allowed(self):
        for origin in ("https://example.com", f"{PREVIEW}.example.com"):
            with self.subTest(origin=origin):
                self.assertIsNone(self.request(origin=origin)["cors"])

    def test_other_hosts_are_rejected(self):
        self.assertEqual(self.request(host="example.com")["status"], 400)

    def test_hosts_and_origins_from_the_environment(self):
        env = {
            "ALLOWED_HOSTS": "a.example.com, b.example.com",
            "CORS_ALLOWED_ORIGINS": "https://example.com",
            "RENDER_EXTERNAL_HOSTNAME": "new.onrender.com",
        }
        for host in ("a.example.com", "b.example.com", "new.onrender.com"):
            with self.subTest(host=host):
                response = self.request(host, "https://example.com", **env)
                self.assertEqual(response["status"], 200)
                self.assertEqual(response["cors"], "https://example.com")

    def test_debug_allows_everything(self):
        response = self.request("localhost:8000", "http://localhost:3000", DEBUG="True")
        self.assertEqual(response["status"], 200)
        self.assertEqual(response["cors"], "*")
        self.assertIsNone(response["hsts"])
        self.assertFalse(response["secure_cookie"])
