"""Environment guard for production settings (R0-14).

Pure validation helpers imported by ``config.settings`` at import time and
exercised directly by ``core.tests_production_settings``.

Production (``ENVIRONMENT=production``) must fail fast on dangerous defaults:

- ``DEBUG=True``
- missing or non-PostgreSQL ``DATABASE_URL`` (no silent SQLite fallback)
- missing / placeholder / ``django-insecure-*`` ``SECRET_KEY``
- empty, wildcard-only or localhost-only ``ALLOWED_HOSTS``
"""
from django.core.exceptions import ImproperlyConfigured

ALLOWED_ENVIRONMENTS = ("development", "production")

DEV_FALLBACK_SECRET_KEY = (
    "dev-only-insecure-key-change-me-please-50-chars-min-xxxxxxxxxxx"
)

INSECURE_SECRET_KEYS = {
    "dev-insecure-key-change-in-prod",
    "change-me-in-production",
    DEV_FALLBACK_SECRET_KEY,
}

_LOCALHOST_HOSTS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "[::1]",
    "::1",
}


def validate_environment(environment):
    """Reject unknown ``ENVIRONMENT`` values (fail closed)."""
    value = (environment or "").strip().lower()
    if value not in ALLOWED_ENVIRONMENTS:
        raise ImproperlyConfigured(
            "ENVIRONMENT must be one of %s (got %r)"
            % (", ".join(ALLOWED_ENVIRONMENTS), environment)
        )
    return value


def _is_insecure_secret_key(secret_key):
    if not secret_key:
        return True
    if secret_key.startswith("django-insecure"):
        return True
    return secret_key in INSECURE_SECRET_KEYS


def _normalize_hosts(allowed_hosts):
    if isinstance(allowed_hosts, str):
        raw = allowed_hosts.split(",")
    else:
        raw = list(allowed_hosts or [])
    return [str(h).strip().lower() for h in raw if str(h).strip()]


def _is_localhost_host(host):
    if host.startswith("["):
        return host.split("]")[0] + "]" in _LOCALHOST_HOSTS
    return host.split(":")[0] in _LOCALHOST_HOSTS


def validate_production_settings(*, debug, secret_key, database_url, allowed_hosts):
    """Validate production configuration and return HTTPS hardening flags.

    Raises ``ImproperlyConfigured`` with the first violated rule.
    """
    if debug:
        raise ImproperlyConfigured("DEBUG must be False in production")

    url = (database_url or "").strip()
    if not url:
        raise ImproperlyConfigured("DATABASE_URL (PostgreSQL) required in production")
    if not url.lower().startswith(("postgres://", "postgresql://")):
        raise ImproperlyConfigured("DATABASE_URL must point to PostgreSQL in production")

    key = (secret_key or "").strip()
    if _is_insecure_secret_key(key):
        raise ImproperlyConfigured("SECRET_KEY must be real in production")

    hosts = _normalize_hosts(allowed_hosts)
    if not hosts:
        raise ImproperlyConfigured("ALLOWED_HOSTS must be set in production")
    if hosts == ["*"]:
        raise ImproperlyConfigured("ALLOWED_HOSTS must not be wildcard-only in production")
    if all(_is_localhost_host(h) for h in hosts):
        raise ImproperlyConfigured("ALLOWED_HOSTS must not be localhost-only in production")

    return {
        "SECURE_SSL_REDIRECT": True,
        "SESSION_COOKIE_SECURE": True,
        "CSRF_COOKIE_SECURE": True,
        "SECURE_HSTS_SECONDS": 31536000,
        "SECURE_HSTS_INCLUDE_SUBDOMAINS": True,
        "SECURE_HSTS_PRELOAD": True,
    }
