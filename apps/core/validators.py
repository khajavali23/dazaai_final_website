"""Checks that many apps can use."""
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils.deconstruct import deconstructible

phone_validator = RegexValidator(
    regex=r"^\+?[0-9]{10,15}\Z",
    message="Enter a valid phone number, 10 to 15 digits. Example: +919876543210",
)


@deconstructible
class MaxFileSizeValidator:
    """Stops files that are bigger than the given size in MB."""

    def __init__(self, max_mb):
        self.max_mb = max_mb

    def __call__(self, file):
        if file.size > self.max_mb * 1024 * 1024:
            raise ValidationError(f"File is too big. Maximum size is {self.max_mb} MB.")

    def __eq__(self, other):
        return isinstance(other, MaxFileSizeValidator) and self.max_mb == other.max_mb
