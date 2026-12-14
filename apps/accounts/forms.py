"""Forms for sign up, login and profiles."""
from django import forms
from django.contrib.auth.forms import (
    AdminUserCreationForm,
    BaseUserCreationForm,
    UserChangeForm,
)
from django.db import transaction

from apps.core.forms import BaseForm
from apps.core.validators import phone_validator

from .models import ClientProfile, StudentProfile, TrainerProfile, User

# ---------- Django admin ----------


class UserAdminAddForm(AdminUserCreationForm):
    """Used by admin to create any user, for example a trainer."""

    class Meta:
        model = User
        fields = ["email", "first_name", "last_name", "phone", "role"]


class UserAdminChangeForm(UserChangeForm):
    """Used by admin to edit a user."""

    class Meta:
        model = User
        fields = "__all__"


# ---------- Sign up ----------


class SignUpForm(BaseUserCreationForm):
    """The role is fixed in the code. A visitor can never choose it."""

    role = None

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.role = self.role
        self.fields["email"].widget.attrs.pop("autofocus", None)
        self.fields["first_name"].required = True
        self.fields["phone"].required = True
        self.fields["phone"].help_text = "Example: 9876543210"
        self.fields["password1"].help_text = "Use 8 or more characters."
        self.fields["password2"].label = "Password again"
        self.fields["password2"].help_text = ""

    def create_profile(self, user):
        raise NotImplementedError

    @transaction.atomic
    def save(self, commit=True):
        user = super().save()
        self.create_profile(user)
        return user


class StudentSignUpForm(SignUpForm):
    role = User.Role.STUDENT

    def create_profile(self, user):
        StudentProfile.objects.create(user=user)


class ClientSignUpForm(SignUpForm):
    role = User.Role.CLIENT

    company_name = forms.CharField(max_length=200)
    field_order = ["company_name"]

    def create_profile(self, user):
        ClientProfile.objects.create(
            user=user, company_name=self.cleaned_data["company_name"]
        )


# ---------- My profile ----------


class MyProfileForm(BaseForm):
    """A person edits their own profile. Email and approval are not here."""

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150, required=False)
    phone = forms.CharField(max_length=16, validators=[phone_validator])

    user_fields = ["first_name", "last_name", "phone"]
    field_order = user_fields

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in self.user_fields:
            self.initial[name] = getattr(self.instance.user, name)

    def save(self, commit=True):
        user = self.instance.user
        for name in self.user_fields:
            setattr(user, name, self.cleaned_data[name])
        user.save(update_fields=self.user_fields)
        return super().save(commit)


class MyStudentForm(MyProfileForm):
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


class MyCompanyForm(MyProfileForm):
    field_order = ["company_name", *MyProfileForm.user_fields]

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
        ]


class MyTrainerForm(MyProfileForm):
    class Meta:
        model = TrainerProfile
        fields = ["photo", "specialization", "experience_years", "bio", "linkedin_url"]
