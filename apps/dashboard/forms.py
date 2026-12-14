"""Forms used only in the admin dashboard."""
from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password

from apps.accounts.models import ClientProfile, StudentProfile, TrainerProfile, User
from apps.core.forms import BaseForm
from apps.core.models import Enquiry
from apps.core.validators import phone_validator
from apps.payments.forms import NEXT_STATUSES, OfflinePaymentForm
from apps.payments.models import Payment
from apps.placements.models import Application, JobOpening, Placement
from apps.services.models import QuoteRequest
from apps.training.models import Batch, Course, CourseModule, Enrollment


class AdminLoginForm(AuthenticationForm):
    """Normal login, but only for admins."""

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_admin:
            # Same message as a wrong password, so we give no hint to strangers.
            raise self.get_invalid_login_error()


# ---------- Shared form ----------

LABELS = {
    "display_order": "Order",
    "is_active": "Show on website",
    "is_featured": "Show on home page",
}

# Names like "Ravi - Python" need more tables. This keeps the page fast.
SELECT_RELATED = {
    StudentProfile: ["user"],
    TrainerProfile: ["user"],
    Batch: ["course"],
    Enrollment: ["student__user", "batch__course"],
    JobOpening: ["client"],
    Application: ["student__user", "job"],
}


class DashboardForm(BaseForm):
    """Every dashboard form: simple labels and fast choice lists."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.label = LABELS.get(name, field.label)
            if isinstance(field, forms.ModelChoiceField):
                related = SELECT_RELATED.get(field.queryset.model)
                if related:
                    field.queryset = field.queryset.select_related(*related)


# ---------- Training ----------


class CourseForm(DashboardForm):
    class Meta:
        model = Course
        fields = [
            "name",
            "category",
            "duration",
            "mode",
            "fee",
            "short_description",
            "description",
            "image",
            "syllabus_pdf",
            "display_order",
            "is_featured",
            "is_active",
        ]


CourseModuleFormSet = forms.inlineformset_factory(
    Course,
    CourseModule,
    form=DashboardForm,
    fields=["title", "topics", "display_order", "is_active"],
    labels={"title": "Module name"},
    extra=1,
)


# ---------- Placements ----------


class PlacementForm(DashboardForm):
    class Meta:
        model = Placement
        fields = [
            "application",
            "salary",
            "offer_date",
            "joining_date",
            "status",
            "admin_note",
        ]
        help_texts = {"application": "Only selected candidates are in this list."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["application"]
        if self.instance.pk:
            field.queryset = field.queryset.filter(pk=self.instance.application_id)
        else:
            field.queryset = field.queryset.filter(
                status=Application.Status.SELECTED, placement__isnull=True
            )


# ---------- Enquiries ----------


class EnquiryForm(DashboardForm):
    """Admin cannot change what the visitor wrote."""

    class Meta:
        model = Enquiry
        fields = ["status", "admin_note"]


# ---------- Payments ----------


class PaymentForm(OfflinePaymentForm, DashboardForm):
    """
    New and pending payments: everything can change.
    Paid: only refund and note. Online, failed or refunded: only the note.
    """

    class Meta:
        model = Payment
        fields = [
            "enrollment",
            "quote_request",
            "amount",
            "method",
            "reference_number",
            "status",
            "paid_at",
            "note",
        ]
        help_texts = {
            "enrollment": "For a course fee.",
            "quote_request": "For a digital service project.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        payment = self.instance
        if not payment.pk:
            self.fields["enrollment"].queryset = self.fields[
                "enrollment"
            ].queryset.exclude(status=Enrollment.Status.CANCELLED)
            self.fields["quote_request"].queryset = QuoteRequest.objects.filter(
                quoted_amount__isnull=False
            )
            return

        is_online = payment.method == Payment.Method.RAZORPAY
        if is_online or payment.status not in NEXT_STATUSES:
            allowed = ["note"]
        elif payment.status == Payment.Status.PAID:
            allowed = ["status", "note"]
        else:
            allowed = list(self.fields)
        for name in list(self.fields):
            if name not in allowed:
                del self.fields[name]


# ---------- People ----------


class LoginFieldsMixin:
    """Email and password rules, the same for every person."""

    def get_user(self):
        raise NotImplementedError

    def set_up_password(self):
        if self.get_user():
            self.fields["password"].help_text = "Leave empty to keep the old password."
        else:
            self.fields["password"].required = True
            self.fields["password"].help_text = (
                "Use 8 or more characters. Give it to the person privately."
            )

    def clean_email(self):
        email = User.objects.normalize_email(self.cleaned_data["email"])
        others = User.objects.filter(email=email)
        if self.get_user():
            others = others.exclude(pk=self.get_user().pk)
        if others.exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        if password:
            validate_password(password, self.get_user())
        return password


def password_field():
    return forms.CharField(
        required=False,
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )


class PersonForm(LoginFieldsMixin, DashboardForm):
    """Saves the login (User) and the profile together."""

    role = None

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(help_text="The person logs in with this email.")
    phone = forms.CharField(
        max_length=16, required=False, validators=[phone_validator]
    )
    password = password_field()
    can_log_in = forms.BooleanField(required=False, initial=True)

    user_fields = ["first_name", "last_name", "email", "phone"]
    field_order = [*user_fields, "password", "can_log_in"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.get_user()
        if user:
            for name in self.user_fields:
                self.initial.setdefault(name, getattr(user, name))
            self.initial.setdefault("can_log_in", user.is_active)
        self.set_up_password()

    def get_user(self):
        return self.instance.user if self.instance.pk else None

    def save(self, commit=True):
        """The page saves inside one transaction, so both are saved or none."""
        user = self.get_user() or User(role=self.role)
        for name in self.user_fields:
            setattr(user, name, self.cleaned_data[name])
        user.is_active = self.cleaned_data["can_log_in"]
        if self.cleaned_data["password"]:
            user.set_password(self.cleaned_data["password"])
        user.save()
        self.instance.user = user
        return super().save(commit)


class StudentForm(PersonForm):
    role = User.Role.STUDENT

    class Meta:
        model = StudentProfile
        fields = [
            "photo",
            "date_of_birth",
            "city",
            "qualification",
            "college",
            "passing_year",
            "experience_years",
            "skills",
            "resume",
            "linkedin_url",
            "is_open_to_work",
        ]


class ClientForm(PersonForm):
    role = User.Role.CLIENT
    field_order = ["company_name", *PersonForm.field_order]

    class Meta:
        model = ClientProfile
        fields = [
            "company_name",
            "contact_designation",
            "industry",
            "company_size",
            "logo",
            "website",
            "gst_number",
            "address",
            "city",
            "state",
            "approval_status",
            "approval_note",
        ]


class TrainerForm(PersonForm):
    role = User.Role.TRAINER

    class Meta:
        model = TrainerProfile
        fields = ["photo", "specialization", "experience_years", "bio", "linkedin_url"]


class AdminUserForm(LoginFieldsMixin, DashboardForm):
    password = password_field()

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone", "is_active"]

    field_order = ["first_name", "last_name", "email", "phone", "password", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["is_active"].label = "Can log in"
        self.fields["is_active"].help_text = ""
        self.set_up_password()

    def get_user(self):
        return self.instance if self.instance.pk else None

    def save(self, commit=True):
        self.instance.role = User.Role.ADMIN
        if self.cleaned_data["password"]:
            self.instance.set_password(self.cleaned_data["password"])
        return super().save(commit)
