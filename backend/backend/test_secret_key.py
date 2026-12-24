import os
import subprocess
import sys
from unittest import TestCase

from django.conf import settings


class SecretKeyTests(TestCase):
    def load_settings(self, **env):
        # Empty values also stop a local .env from filling them in.
        return subprocess.run(
            [sys.executable, "-c", "import backend.settings"],
            cwd=settings.BASE_DIR,
            env={**os.environ, "SECRET_KEY": "", "DEBUG": "", **env},
            capture_output=True,
            text=True,
        )

    def test_missing_key_fails_outside_debug(self):
        result = self.load_settings()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)

    def test_committed_key_fails_outside_debug(self):
        from backend.settings import INSECURE_SECRET_KEY

        result = self.load_settings(SECRET_KEY=INSECURE_SECRET_KEY)
        self.assertNotEqual(result.returncode, 0)

    def test_own_key_loads(self):
        result = self.load_settings(SECRET_KEY="a-real-key")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_debug_allows_missing_key(self):
        result = self.load_settings(DEBUG="True")
        self.assertEqual(result.returncode, 0, result.stderr)
