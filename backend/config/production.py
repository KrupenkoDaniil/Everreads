from os import environ

from .settings import *
from .settings import DEFAULT_FROM_EMAIL, EMAIL_HOST
from .settings import MIDDLEWARE as BASE_MIDDLEWARE
from .settings import PROJECT_DIR

DEBUG = False
SECRET_KEY = environ["DJANGO_SECRET_KEY"]
ALLOWED_HOSTS = [environ["DJANGO_HOST"]]

# The HTTPS proxy supplies this header. Publish the container port on loopback only.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 86400
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": "/data/db.sqlite3",
    }
}

MIDDLEWARE = [BASE_MIDDLEWARE[0], "whitenoise.middleware.WhiteNoiseMiddleware", *BASE_MIDDLEWARE[1:]]
STATIC_URL = "/static/"
STATIC_ROOT = PROJECT_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

ACCOUNT_EMAIL_ENABLED = bool(EMAIL_HOST and DEFAULT_FROM_EMAIL)
if not ACCOUNT_EMAIL_ENABLED:
    EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
