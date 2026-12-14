"""Forms for the trainer."""
from django import forms

from apps.core.forms import BaseForm

from .models import ClassRecord, ClassSession

Attendance = ClassRecord.Attendance


class TrainerClassForm(BaseForm):
    class Meta:
        model = ClassSession
        fields = [
            "title",
            "class_date",
            "topics",
            "video_file",
            "video_link",
            "notes_file",
        ]


class AttendanceForm(forms.Form):
    """One tick box for each student. Tick = present."""

    def __init__(self, *args, class_session, enrollments, **kwargs):
        super().__init__(*args, **kwargs)
        self.class_session = class_session
        self.enrollments = list(enrollments)
        saved = dict(
            class_session.records.exclude(attendance="").values_list(
                "enrollment_id", "attendance"
            )
        )
        for item in self.enrollments:
            # The first time, everybody is ticked. The trainer removes a few.
            is_present = saved.get(item.pk) == Attendance.PRESENT if saved else True
            self.fields[f"student_{item.pk}"] = forms.BooleanField(
                label=str(item.student), required=False, initial=is_present
            )

    def save(self):
        for item in self.enrollments:
            is_present = self.cleaned_data[f"student_{item.pk}"]
            ClassRecord.objects.update_or_create(
                class_session=self.class_session,
                enrollment=item,
                defaults={
                    "attendance": (
                        Attendance.PRESENT if is_present else Attendance.ABSENT
                    )
                },
            )
