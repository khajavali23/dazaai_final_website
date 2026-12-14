"""Where private files are saved."""
from django.conf import settings
from django.core.files.storage import FileSystemStorage


def private_storage():
    """
    Files here are not in media/, so the web server never shows them.
    The /files/ link goes to PrivateFileView, which checks the person first.
    """
    return FileSystemStorage(
        location=settings.PRIVATE_MEDIA_ROOT, base_url="/files/"
    )
