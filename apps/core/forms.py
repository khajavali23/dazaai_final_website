"""Forms for the core app, and the base form for every page."""
from datetime import timedelta

from django import forms
from django.utils import timezone

from .models import Division, Enquiry, Subscriber


class BaseForm(forms.ModelForm):
    """Adds date and time pickers, and smaller text boxes."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field, forms.DateTimeField):
                field.widget = forms.DateTimeInput(
                    attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
                )
            elif isinstance(field, forms.DateField):
                field.widget = forms.DateInput(
                    attrs={"type": "date"}, format="%Y-%m-%d"
                )
            elif isinstance(field, forms.TimeField):
                field.widget = forms.TimeInput(attrs={"type": "time"}, format="%H:%M")
            elif isinstance(field.widget, forms.Textarea):
                field.widget.attrs["rows"] = 4


class ContactForm(BaseForm):
    """The letter on the Contact page."""

    division = forms.ChoiceField(
        choices=[
            (Division.STAFFING, "Staffing"),
            (Division.TRAINING, "Training"),
            (Division.SERVICES, "Services"),
            (Division.JOBS, "Jobs"),
            (Division.MAIN, "Something else"),
        ],
        widget=forms.RadioSelect,
        initial=Division.MAIN,
    )
    # People cannot see this box. Only spam programs fill it.
    website = forms.CharField(required=False)

    class Meta:
        model = Enquiry
        fields = ["name", "division", "message", "email", "phone"]
        error_messages = {
            "name": {"required": "Please write your name."},
            "message": {"required": "Please write your message."},
            "email": {
                "required": "Please write your email, so we can answer you.",
                "invalid": "Please write a correct email. Example: name@gmail.com",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, value in (("name", "name"), ("email", "email"), ("phone", "tel")):
            self.fields[name].widget.attrs["autocomplete"] = value
        self.fields["phone"].widget.input_type = "tel"
        self.fields["phone"].widget.attrs["placeholder"] = "9876543210"

    def clean_phone(self):
        return self.cleaned_data["phone"].strip()

    def save(self, commit=True):
        """Spam is not saved. The same letter twice (a double click) is saved once."""
        data = self.cleaned_data
        if data["website"]:
            return None
        same = Enquiry.objects.filter(
            email=data["email"],
            message=data["message"],
            created_at__gte=timezone.now() - timedelta(hours=1),
        ).first()
        return same or super().save(commit)


class NewsletterForm(forms.Form):
    email = forms.EmailField(
        max_length=254,
        error_messages={
            "required": "Please enter your email.",
            "invalid": "Please enter a correct email. Example: name@gmail.com",
        },
    )
    # People cannot see this box. Only spam programs fill it.
    website = forms.CharField(required=False)

    def save(self):
        """The same email again is fine. We do not say that it was there before."""
        if not self.cleaned_data["website"]:
            Subscriber.objects.get_or_create(email=self.cleaned_data["email"].lower())
