"""Forms for hiring requests."""
from apps.core.forms import BaseForm

from .models import HiringRequest


class ClientHiringForm(BaseForm):
    class Meta:
        model = HiringRequest
        fields = [
            "service",
            "industry",
            "job_title",
            "positions",
            "description",
            "skills_required",
            "location",
            "work_mode",
            "min_experience",
            "max_experience",
            "min_salary",
            "max_salary",
            "needed_by",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ["service", "industry"]:
            self.fields[name].queryset = self.fields[name].queryset.active()
