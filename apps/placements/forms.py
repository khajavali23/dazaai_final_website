"""Forms for job openings, applications and interviews."""
from apps.core.forms import BaseForm

from .models import Application, JobOpening


class ApplyForm(BaseForm):
    class Meta:
        model = Application
        fields = ["cover_note"]


class ClientJobForm(BaseForm):
    class Meta:
        model = JobOpening
        fields = [
            "title",
            "description",
            "skills_required",
            "industry",
            "job_type",
            "work_mode",
            "location",
            "positions",
            "min_experience",
            "max_experience",
            "min_salary",
            "max_salary",
            "last_date",
            "status",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.client.is_approved:
            status = self.fields["status"]
            status.choices = [
                choice
                for choice in status.choices
                if choice[0] != JobOpening.Status.OPEN
            ]
            status.help_text = "You can open the job after our team approves you."
