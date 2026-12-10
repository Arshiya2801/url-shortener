"""Settings for the public Render service."""

import os

import dj_database_url

from .settings_local import *


SECRET_KEY = os.environ["SECRET_KEY"]
DEBUG = False
PUBLIC_HOST = os.environ["RENDER_EXTERNAL_HOSTNAME"]
ALLOWED_HOSTS = [PUBLIC_HOST]
BASE_URL = f"https://{PUBLIC_HOST}/"

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 3600
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

DATABASES = {"default": dj_database_url.parse(os.environ["DATABASE_URL"], conn_max_age=60)}

MIDDLEWARE = [
    MIDDLEWARE[0],
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *MIDDLEWARE[1:],
]
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
