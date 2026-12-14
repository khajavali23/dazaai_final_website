"""Settings for your own computer."""
from .base import *  # noqa: F401,F403

# Print emails in the terminal instead of sending them.
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}
