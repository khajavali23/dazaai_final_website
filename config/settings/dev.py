"""Settings for your own computer."""
from .base import *  # noqa: F401,F403

# Without an email password in .env, print emails in the terminal.
if not (EMAIL_USER and EMAIL_PASSWORD):  # noqa: F405
    MAILERS = {
        "default": {
            "BACKEND": "django.core.mail.backends.console.EmailBackend",
        },
    }
