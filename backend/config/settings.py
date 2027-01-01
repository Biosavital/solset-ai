from pathlib import Path
from datetime import timedelta
from django.core.exceptions import ImproperlyConfigured
from decouple import config, Csv
import dj_database_url

from config.env_guard import (
    DEV_FALLBACK_SECRET_KEY,
    INSECURE_SECRET_KEYS,
    validate_environment,
    validate_production_settings,
)

BASE_DIR = Path(__file__).resolve().parent.parent

ENVIRONMENT = validate_environment(config('ENVIRONMENT', default='development'))

DEBUG = config('DEBUG', default=False, cast=bool)
SECRET_KEY = config('SECRET_KEY', default='').strip()
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())
DATABASE_URL = config('DATABASE_URL', default='').strip()

if ENVIRONMENT == 'production':
    # R0-14: fail fast on unsafe production configuration (DEBUG, real
    # SECRET_KEY, PostgreSQL DATABASE_URL, non-local ALLOWED_HOSTS) and turn
    # on HTTPS hardening flags.
    globals().update(validate_production_settings(
        debug=DEBUG,
        secret_key=SECRET_KEY,
        database_url=DATABASE_URL,
        allowed_hosts=ALLOWED_HOSTS,
    ))
elif not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = DEV_FALLBACK_SECRET_KEY
    else:
        raise ImproperlyConfigured(
            'SECRET_KEY environment variable must be set when DEBUG=False'
        )
elif not DEBUG and SECRET_KEY in INSECURE_SECRET_KEYS:
    raise ImproperlyConfigured(
        'SECRET_KEY ناامن است؛ در حالت DEBUG=False حتماً SECRET_KEY واقعی تنظیم کنید.'
    )

CSRF_TRUSTED_ORIGINS = config(
    'CSRF_TRUSTED_ORIGINS',
    default='http://localhost,http://127.0.0.1',
    cast=Csv(),
)
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'drf_spectacular',
    'corsheaders',

    # Local
    'core',
    'apps.crm',
    'apps.projects',
    'apps.workflow',
    'apps.engineering',
    'apps.commercial',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'core.middleware.AuditRequestMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# اگر DATABASE_URL هست (روی Render) → Postgres
# وگرنه → SQLite لوکال (در ENVIRONMENT=production اجباری است، R0-14)
if DATABASE_URL:
    DATABASES = {
        'default': dj_database_url.config(default=DATABASE_URL, conn_max_age=600)
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_USER_MODEL = 'core.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'fa-ir'
TIME_ZONE = 'Asia/Tehran'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# DRF
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'core.auth.AuditableClientJWTAuthentication',
        'core.auth.AuditableJWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# DRF Spectacular — API Documentation
SPECTACULAR_SETTINGS = {
    'TITLE': 'Solset-IR API',
    'DESCRIPTION': 'API documentation for Solset-IR — solar EPC platform',
    'VERSION': '0.1.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'COMPONENT_SPLIT_REQUEST': True,
}

# JWT
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=2),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# CORS
CORS_ALLOWED_ORIGINS = config(
    'CORS_ALLOWED_ORIGINS',
    default='http://localhost:5173,http://127.0.0.1:5173',
    cast=Csv(),
)
CORS_ALLOW_CREDENTIALS = True

# Public inquiry intake (DEV-04)
# Beta is single-organization: public inquiries are assigned to this tenant.
# Empty value fails closed (HTTP 503) until explicitly configured.
PUBLIC_INQUIRY_TENANT_CODE = config('PUBLIC_INQUIRY_TENANT_CODE', default='').strip()
PUBLIC_INQUIRY_CONSENT_VERSION = config('PUBLIC_INQUIRY_CONSENT_VERSION', default='v1.0')
PUBLIC_INQUIRY_PRIVACY_URL = config('PUBLIC_INQUIRY_PRIVACY_URL', default='')
PUBLIC_INQUIRY_THROTTLE_COUNT = config('PUBLIC_INQUIRY_THROTTLE_COUNT', default=5, cast=int)
PUBLIC_INQUIRY_THROTTLE_WINDOW_SECONDS = config(
    'PUBLIC_INQUIRY_THROTTLE_WINDOW_SECONDS', default=3600, cast=int,
)
PUBLIC_INQUIRY_TRUST_XFF = config('PUBLIC_INQUIRY_TRUST_XFF', default=False, cast=bool)