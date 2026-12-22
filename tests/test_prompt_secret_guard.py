import json
import pathlib
import subprocess
import sys
import unittest

GUARD = pathlib.Path(__file__).resolve().parent.parent / "hooks" / "prompt_secret_guard.py"
FAKE = "S3cret" + "Pass"


def blocked(prompt):
    res = subprocess.run(
        [sys.executable, str(GUARD)], input=json.dumps({"prompt": prompt}), capture_output=True, text=True, check=True
    )
    return '"block"' in res.stdout


class PromptSecretGuard(unittest.TestCase):
    def test_blocks_keys_and_database_passwords(self):
        for prompt in (
            "-----BEGIN PRIVATE" + " KEY-----",
            "-----BEGIN RSA PRIVATE" + " KEY-----",
            "-----BEGIN ENCRYPTED PRIVATE" + " KEY-----",
            f"postgres://appuser:{FAKE}@db.example.com/app",
            f"postgresql+psycopg2://appuser:{FAKE}@db.example.com/app",
            f"redis://:{FAKE}@cache.example.com:6379/0",
            f"rediss://:{FAKE}@cache.example.com:6379/0",
            f"amqps://appuser:{FAKE}@mq.example.com/vhost",
        ):
            with self.subTest(prompt=prompt):
                self.assertTrue(blocked(prompt))

    def test_allows_urls_without_passwords_and_the_override(self):
        for prompt in (
            "redis://cache.example.com:6379/0",
            "postgresql://localhost:5432/app, ask me@example.com",
            "-----BEGIN PUBLIC KEY-----",
            f"redis://:{FAKE}@cache.example.com:6379/0 #allow-secret",
        ):
            with self.subTest(prompt=prompt):
                self.assertFalse(blocked(prompt))


if __name__ == "__main__":
    unittest.main()
