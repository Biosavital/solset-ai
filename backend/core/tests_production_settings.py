"""R0-14: production settings guard tests."""
import os
import subprocess
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.env_guard import validate_environment, validate_production_settings

BACKEND_DIR = Path(__file__).resolve().parent.parent

VALID_PRODUCTION = dict(
    debug=False,
    secret_key="prod-9f2c4b7a1e6d8c3f5a0b2d4e6f8a1c3b5d7e9f0a",
    database_url="postgres://solset:secret@db.internal:5432/solset",
    allowed_hosts=["api.solset.example", "solset.example"],
)

_IMPORT_GUARD_KEYS = (
    "ENVIRONMENT", "DEBUG", "SECRET_KEY", "DATABASE_URL", "ALLOWED_HOSTS",
)


class ProductionSettingsGuardTests(SimpleTestCase):
    # ------------------------------------------------------------ pure helpers
    def test_valid_production_config_returns_security_flags(self):
        flags = validate_production_settings(**VALID_PRODUCTION)
        self.assertTrue(flags["SECURE_SSL_REDIRECT"])
        self.assertTrue(flags["SESSION_COOKIE_SECURE"])
        self.assertTrue(flags["CSRF_COOKIE_SECURE"])
        self.assertGreaterEqual(flags["SECURE_HSTS_SECONDS"], 31536000)
        self.assertTrue(flags["SECURE_HSTS_INCLUDE_SUBDOMAINS"])
        self.assertTrue(flags["SECURE_HSTS_PRELOAD"])

        for scheme in ("postgres://", "postgresql://"):
            with self.subTest(scheme=scheme):
                cfg = dict(VALID_PRODUCTION, database_url=scheme + "u:p@db:5432/x")
                self.assertTrue(validate_production_settings(**cfg)["SECURE_SSL_REDIRECT"])

    def test_production_debug_true_raises(self):
        with self.assertRaisesMessage(
            ImproperlyConfigured, "DEBUG must be False in production"
        ):
            validate_production_settings(**dict(VALID_PRODUCTION, debug=True))

    def test_production_missing_database_url_raises(self):
        for url in ("", "   ", None):
            with self.subTest(url=url):
                with self.assertRaisesMessage(
                    ImproperlyConfigured,
                    "DATABASE_URL (PostgreSQL) required in production",
                ):
                    validate_production_settings(
                        **dict(VALID_PRODUCTION, database_url=url)
                    )

    def test_production_sqlite_database_url_raises(self):
        with self.assertRaisesMessage(
            ImproperlyConfigured,
            "DATABASE_URL must point to PostgreSQL in production",
        ):
            validate_production_settings(
                **dict(VALID_PRODUCTION, database_url="sqlite:///db.sqlite3")
            )

    def test_production_insecure_secret_key_raises(self):
        bad_keys = (
            "",
            None,
            "django-insecure-abc123",
            "django-insecure-",
            "change-me-in-production",
            "dev-insecure-key-change-in-prod",
            "dev-only-insecure-key-change-me-please-50-chars-min-xxxxxxxxxxx",
        )
        for key in bad_keys:
            with self.subTest(key=key):
                with self.assertRaisesMessage(
                    ImproperlyConfigured, "SECRET_KEY must be real in production"
                ):
                    validate_production_settings(
                        **dict(VALID_PRODUCTION, secret_key=key)
                    )

    def test_production_allowed_hosts_must_not_be_local_or_wildcard(self):
        for hosts in ([], ["localhost"], ["localhost", "127.0.0.1"], ["*"], ""):
            with self.subTest(hosts=hosts):
                with self.assertRaises(ImproperlyConfigured):
                    validate_production_settings(
                        **dict(VALID_PRODUCTION, allowed_hosts=hosts)
                    )

        # A real host is accepted even when a localhost alias is also present.
        flags = validate_production_settings(
            **dict(VALID_PRODUCTION, allowed_hosts=["api.solset.example", "localhost"])
        )
        self.assertTrue(flags["SECURE_SSL_REDIRECT"])

    def test_environment_values(self):
        self.assertEqual(validate_environment("development"), "development")
        self.assertEqual(validate_environment("production"), "production")
        for bad in ("staging", "prod", "", None):
            with self.subTest(env=bad):
                with self.assertRaises(ImproperlyConfigured):
                    validate_environment(bad)

    # ------------------------------------------------- settings import (subprocess)
    def _run_settings_import(self, overrides, script="import config.settings"):
        env = os.environ.copy()
        for key in _IMPORT_GUARD_KEYS:
            env.pop(key, None)
        env.update(overrides)
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, "-c", script],
            cwd=str(BACKEND_DIR),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )

    def test_settings_import_fails_in_production_with_debug_true(self):
        res = self._run_settings_import({
            "ENVIRONMENT": "production",
            "DEBUG": "True",
            "SECRET_KEY": VALID_PRODUCTION["secret_key"],
            "DATABASE_URL": VALID_PRODUCTION["database_url"],
            "ALLOWED_HOSTS": "api.solset.example",
        })
        self.assertNotEqual(res.returncode, 0, res.stdout)
        self.assertIn("DEBUG must be False in production", res.stderr)

    def test_settings_import_fails_in_production_without_database_url(self):
        res = self._run_settings_import({
            "ENVIRONMENT": "production",
            "DEBUG": "False",
            "SECRET_KEY": VALID_PRODUCTION["secret_key"],
            "ALLOWED_HOSTS": "api.solset.example",
        })
        self.assertNotEqual(res.returncode, 0, res.stdout)
        self.assertIn("DATABASE_URL (PostgreSQL) required in production", res.stderr)

    def test_settings_import_succeeds_with_valid_production_config(self):
        script = (
            "import config.settings as s;"
            "print(s.DEBUG, s.SECURE_SSL_REDIRECT, s.SESSION_COOKIE_SECURE,"
            " s.CSRF_COOKIE_SECURE, s.SECURE_HSTS_SECONDS,"
            " s.SECURE_HSTS_INCLUDE_SUBDOMAINS, s.SECURE_HSTS_PRELOAD)"
        )
        res = self._run_settings_import({
            "ENVIRONMENT": "production",
            "DEBUG": "False",
            "SECRET_KEY": VALID_PRODUCTION["secret_key"],
            "DATABASE_URL": VALID_PRODUCTION["database_url"],
            "ALLOWED_HOSTS": "api.solset.example",
        }, script=script)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(
            res.stdout.strip().split(),
            ["False", "True", "True", "True", "31536000", "True", "True"],
        )
