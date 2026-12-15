from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import (
    FileExtensionValidator,
    MaxValueValidator,
    MinValueValidator,
)
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel
from apps.core.storage import private_storage
from apps.core.uploads import random_name
from apps.core.validators import MaxFileSizeValidator, phone_validator

from .managers import UserManager


def resume_path(instance, filename):
    return random_name("resumes", filename)


def photo_path(instance, filename):
    return random_name("photos", filename)


def logo_path(instance, filename):
    return random_name("company_logos", filename)


class User(AbstractUser):
    """One login table for everyone. The role decides what they can do."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        STUDENT = "student", "Student"
        CLIENT = "client", "Client"
        TRAINER = "trainer", "Trainer"

    username = None
    email = models.EmailField(
        unique=True,
        error_messages={"unique": "An account with this email already exists."},
    )
    phone = models.CharField(max_length=16, blank=True, validators=[phone_validator])
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT)

    # A student can use one device at a time. See devices.py.
    device_key = models.CharField(max_length=32, blank=True, editable=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        self.email = UserManager.normalize_email(self.email)
        super().save(*args, **kwargs)

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_client(self):
        return self.role == self.Role.CLIENT

    @property
    def is_trainer(self):
        return self.role == self.Role.TRAINER


class StudentProfile(TimeStampedModel):
    """Details of a student or an outside job candidate."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
        limit_choices_to={"role": User.Role.STUDENT},
    )
    photo = models.ImageField(
        upload_to=photo_path, blank=True, validators=[MaxFileSizeValidator(2)]
    )
    date_of_birth = models.DateField(null=True, blank=True)
    city = models.CharField(max_length=100, blank=True)
    qualification = models.CharField(
        max_length=150, blank=True, help_text="Example: B.Tech CSE"
    )
    college = models.CharField(max_length=200, blank=True)
    passing_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1970), MaxValueValidator(2100)],
    )
    experience_years = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Use 0 for freshers.",
    )
    skills = models.TextField(
        blank=True, help_text="Separate with commas. Example: Python, Django, SQL"
    )
    resume = models.FileField(
        upload_to=resume_path,
        storage=private_storage,
        blank=True,
        validators=[
            FileExtensionValidator(["pdf", "doc", "docx"]),
            MaxFileSizeValidator(5),
        ],
        help_text="PDF or Word file, up to 5 MB.",
    )
    linkedin_url = models.URLField(blank=True)
    is_open_to_work = models.BooleanField(default=True)

    # Recording tries on class videos. After MAX_STRIKES, all videos lock until
    # admin opens them again.
    MAX_STRIKES = 3
    video_strikes = models.PositiveSmallIntegerField(default=0, editable=False)
    last_strike_at = models.DateTimeField(null=True, blank=True, editable=False)
    videos_locked = models.BooleanField(
        "videos",
        default=False,
        choices=[(False, "Videos open"), (True, "Videos locked")],
        editable=False,
    )
    # When the student promised not to record or share the class videos.
    video_promise_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.user.get_full_name() or self.user.email

    @property
    def can_play_videos(self):
        return bool(self.video_promise_at) and not self.videos_locked

    def add_strike(self):
        """The student pressed a recording key. Call this inside a transaction."""
        me = type(self).objects.select_for_update().get(pk=self.pk)
        now = timezone.now()
        is_repeat = me.last_strike_at and now - me.last_strike_at < timedelta(seconds=3)
        if not me.videos_locked and not is_repeat:  # one press can send two messages
            me.video_strikes += 1
            me.last_strike_at = now
            me.videos_locked = me.video_strikes >= self.MAX_STRIKES
            me.save(
                update_fields=[
                    "video_strikes", "last_strike_at", "videos_locked", "updated_at"
                ]
            )
        return me


class ClientProfile(TimeStampedModel):
    """Details of a company. Admin must approve it before it can post jobs."""

    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    class CompanySize(models.TextChoices):
        SMALL = "1-50", "1 to 50"
        MEDIUM = "51-200", "51 to 200"
        LARGE = "201-1000", "201 to 1000"
        ENTERPRISE = "1000+", "More than 1000"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="client_profile",
        limit_choices_to={"role": User.Role.CLIENT},
    )
    company_name = models.CharField(max_length=200)
    logo = models.ImageField(
        upload_to=logo_path, blank=True, validators=[MaxFileSizeValidator(2)]
    )
    industry = models.ForeignKey(
        "staffing.Industry",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clients",
    )
    contact_designation = models.CharField(
        max_length=100, blank=True, help_text="Example: HR Manager"
    )
    company_size = models.CharField(
        max_length=10, choices=CompanySize.choices, blank=True
    )
    website = models.URLField(blank=True)
    gst_number = models.CharField("GST number", max_length=15, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)

    approval_status = models.CharField(
        max_length=10,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        db_index=True,
    )
    approval_note = models.TextField(
        blank=True, help_text="Reason, if the company is rejected."
    )

    class Meta:
        ordering = ["company_name"]

    def __str__(self):
        return self.company_name

    @property
    def is_approved(self):
        return self.approval_status == self.ApprovalStatus.APPROVED


class TrainerProfile(TimeStampedModel):
    """Details of a trainer. Admin creates trainers."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="trainer_profile",
        limit_choices_to={"role": User.Role.TRAINER},
    )
    photo = models.ImageField(
        upload_to=photo_path, blank=True, validators=[MaxFileSizeValidator(2)]
    )
    specialization = models.CharField(
        max_length=200, blank=True, help_text="Example: Python Full Stack"
    )
    experience_years = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=0,
        validators=[MinValueValidator(0)],
    )
    bio = models.TextField(blank=True)
    linkedin_url = models.URLField(blank=True)

    class Meta:
        ordering = ["user__first_name"]

    def __str__(self):
        return self.user.get_full_name() or self.user.email
