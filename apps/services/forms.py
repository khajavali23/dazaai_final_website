"""Forms for quote requests."""
from apps.core.forms import BaseForm

from .models import QuoteRequest


class ClientQuoteForm(BaseForm):
    class Meta:
        model = QuoteRequest
        fields = [
            "service",
            "project_title",
            "description",
            "budget",
            "needed_by",
            "attachment",
            "phone",
        ]
        help_texts = {"phone": "We will call this number."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["service"].queryset = self.fields["service"].queryset.active()
