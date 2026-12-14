"""Helpers for uploaded files."""
from pathlib import Path
from uuid import uuid4


def random_name(folder, filename):
    """Give each upload a random name, so nobody can guess it."""
    return f"{folder}/{uuid4().hex}{Path(filename).suffix.lower()}"
