"""Settings for the live server."""
from decouple import Csv, config

from .base import *  # noqa: F401,F403

# Always off on the live site, even if .env says True.
DEBUG = False

# Example: https://dzaaai.com,https://www.dzaaai.com
CSRF_TRUSTED_ORIGINS = config("CSRF_TRUSTED_ORIGINS", default="", cast=Csv())

# Use HTTPS only
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Browsers remember to use HTTPS. Start with 1 hour, increase after testing.
SECURE_HSTS_SECONDS = config("SECURE_HSTS_SECONDS", default=3600, cast=int)
