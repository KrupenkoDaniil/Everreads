from os import environ

from .settings import *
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

EMAIL_HOST = environ.get("DJANGO_SMTP_HOST", "")
ACCOUNT_EMAIL_ENABLED = bool(EMAIL_HOST)
if ACCOUNT_EMAIL_ENABLED:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_PORT = int(environ.get("DJANGO_SMTP_PORT", "587"))
    EMAIL_HOST_USER = environ.get("DJANGO_SMTP_USER", "")
    EMAIL_HOST_PASSWORD = environ.get("DJANGO_SMTP_PASSWORD", "")
    EMAIL_USE_SSL = EMAIL_PORT == 465
    EMAIL_USE_TLS = not EMAIL_USE_SSL
    EMAIL_TIMEOUT = 10
    DEFAULT_FROM_EMAIL = environ["DJANGO_FROM_EMAIL"]
else:
    EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
