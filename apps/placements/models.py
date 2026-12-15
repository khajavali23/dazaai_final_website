from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.models import ClientProfile
from apps.core.models import TimeStampedModel
from apps.staffing.models import HiringRequest


# ---------- Jobs ----------


class JobOpeningQuerySet(models.QuerySet):
    def open(self):
        """Jobs that students can see and apply for today."""
        return self.filter(
            models.Q(last_date__isnull=True)
            | models.Q(last_date__gte=timezone.localdate()),
            status=JobOpening.Status.OPEN,
            client__approval_status=ClientProfile.ApprovalStatus.APPROVED,
        )


class JobOpening(TimeStampedModel):
    """A job that students and outside candidates can apply for."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        OPEN = "open", "Open"
        ON_HOLD = "on_hold", "On Hold"
        CLOSED = "closed", "Closed"

    class JobType(models.TextChoices):
        PERMANENT = "permanent", "Permanent"
        CONTRACT = "contract", "Contract"
        CONTRACT_TO_HIRE = "contract_to_hire", "Contract to Hire"
        TEMPORARY = "temporary", "Temporary"
        INTERNSHIP = "internship", "Internship"

    client = models.ForeignKey(
        "accounts.ClientProfile", on_delete=models.PROTECT, related_name="job_openings"
    )
    hiring_request = models.ForeignKey(
        "staffing.HiringRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="job_openings",
        help_text="Choose one if this job came from a hiring request.",
    )
    industry = models.ForeignKey(
        "staffing.Industry",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="job_openings",
    )

    title = models.CharField(max_length=150, help_text="Example: Python Developer")
    slug = models.SlugField(max_length=170, unique=True, editable=False)
    description = models.TextField()
    skills_required = models.TextField(
        blank=True, help_text="Separate with commas. Example: Python, Django, SQL"
    )
    job_type = models.CharField(
        max_length=20, choices=JobType.choices, default=JobType.PERMANENT
    )
    work_mode = models.CharField(
        max_length=10,
        choices=HiringRequest.WorkMode.choices,
        default=HiringRequest.WorkMode.OFFICE,
    )
    location = models.CharField(max_length=150, blank=True)
    positions = models.PositiveIntegerField(
        "Number of people", default=1, validators=[MinValueValidator(1)]
    )
    min_experience = models.PositiveSmallIntegerField(
        "Minimum experience (years)", default=0, validators=[MaxValueValidator(50)]
    )
    max_experience = models.PositiveSmallIntegerField(
        "Maximum experience (years)",
        null=True,
        blank=True,
        validators=[MaxValueValidator(50)],
    )
    min_salary = models.PositiveIntegerField(
        "Minimum salary per year (₹)", null=True, blank=True
    )
    max_salary = models.PositiveIntegerField(
        "Maximum salary per year (₹)", null=True, blank=True
    )
    last_date = models.DateField("Last date to apply", null=True, blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True
    )

    objects = JobOpeningQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(positions__gte=1),
                name="job_positions_at_least_1",
                violation_error_message="Number of people must be 1 or more.",
            ),
            models.CheckConstraint(
                condition=models.Q(max_experience__isnull=True)
                | models.Q(max_experience__gte=models.F("min_experience")),
                name="job_experience_range",
                violation_error_message=(
                    "Maximum experience cannot be less than minimum experience."
                ),
            ),
            models.CheckConstraint(
                condition=models.Q(min_salary__isnull=True)
                | models.Q(max_salary__isnull=True)
                | models.Q(max_salary__gte=models.F("min_salary")),
                name="job_salary_range",
                violation_error_message=(
                    "Maximum salary cannot be less than minimum salary."
                ),
            ),
        ]

    def __str__(self):
        return f"{self.title} - {self.client}"

    def clean(self):
        super().clean()
        if not self.client_id:
            return
        if self.status == self.Status.OPEN and not self.client.is_approved:
            raise ValidationError(
                {"status": "Admin must approve this company before the job can open."}
            )
        if self.hiring_request and self.hiring_request.client_id != self.client_id:
            raise ValidationError(
                {"hiring_request": "This hiring request is from another company."}
            )

    def save(self, *args, **kwargs):
        if not self.slug:
            # Many jobs have the same title, so we add a short random part.
            base = slugify(self.title) or "job"
            self.slug = f"{base}-{uuid4().hex[:8]}"
        super().save(*args, **kwargs)

    @property
    def skill_list(self):
        return [text.strip() for text in self.skills_required.split(",") if text.strip()]

    @property
    def is_open(self):
        """Same rule as JobOpening.objects.open(), for one job."""
        return (
            self.status == self.Status.OPEN
            and self.client.is_approved
            and (self.last_date is None or self.last_date >= timezone.localdate())
        )


# ---------- Applications ----------


class ApplicationQuerySet(models.QuerySet):
    def visible_to_client(self):
        """Approved companies see a candidate after our team shortlists them."""
        return self.filter(
            job__client__approval_status=ClientProfile.ApprovalStatus.APPROVED,
            status__in=[
                Application.Status.SHORTLISTED,
                Application.Status.INTERVIEW,
                Application.Status.SELECTED,
            ],
        )


class Application(TimeStampedModel):
    """A student applies for a job."""

    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        SHORTLISTED = "shortlisted", "Shortlisted"
        INTERVIEW = "interview", "Interview"
        SELECTED = "selected", "Selected"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"

    job = models.ForeignKey(
        JobOpening, on_delete=models.PROTECT, related_name="applications"
    )
    student = models.ForeignKey(
        "accounts.StudentProfile",
        on_delete=models.PROTECT,
        related_name="applications",
    )
    cover_note = models.TextField(
        blank=True, max_length=2000, help_text="Why are you good for this job?"
    )
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.APPLIED, db_index=True
    )
    admin_note = models.TextField(blank=True, help_text="Only admin can see this.")

    objects = ApplicationQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "student"],
                name="one_application_per_student_per_job",
                violation_error_message="This student already applied for this job.",
            )
        ]

    def __str__(self):
        return f"{self.student} - {self.job.title}"

    def clean(self):
        super().clean()
        if self._state.adding and self.job_id and not self.job.is_open:
            raise ValidationError({"job": "This job is not open now."})


# ---------- Interviews ----------


class Interview(TimeStampedModel):
    """One interview round for an application."""

    class Mode(models.TextChoices):
        ONLINE = "online", "Online"
        PHONE = "phone", "Phone"
        IN_PERSON = "in_person", "In Person"

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        MISSED = "missed", "Missed"
        CANCELLED = "cancelled", "Cancelled"

    class Result(models.TextChoices):
        PENDING = "pending", "Pending"
        PASSED = "passed", "Passed"
        FAILED = "failed", "Failed"

    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="interviews"
    )
    round_number = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1)]
    )
    round_name = models.CharField(
        max_length=100, blank=True, help_text="Example: Technical, HR"
    )
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.ONLINE)
    scheduled_at = models.DateTimeField()
    meeting_link = models.URLField(blank=True, help_text="For online interviews.")
    location = models.CharField(
        max_length=250, blank=True, help_text="For in person interviews."
    )
    interviewer_name = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.SCHEDULED, db_index=True
    )
    result = models.CharField(
        max_length=10, choices=Result.choices, default=Result.PENDING
    )
    feedback = models.TextField(
        blank=True, help_text="For admin and the company. The student cannot see this."
    )

    class Meta:
        ordering = ["scheduled_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["application", "round_number"],
                name="unique_interview_round",
                violation_error_message="This round already exists for this candidate.",
            ),
            models.CheckConstraint(
                condition=models.Q(result="pending") | models.Q(status="completed"),
                name="interview_result_needs_completed",
                violation_error_message=(
                    "Mark the interview as completed before you add a result."
                ),
            ),
        ]

    def __str__(self):
        return f"Round {self.round_number} - {self.application}"


# ---------- Placements ----------


class Placement(TimeStampedModel):
    """A selected candidate gets the job."""

    class Status(models.TextChoices):
        OFFERED = "offered", "Offered"
        JOINED = "joined", "Joined"
        NOT_JOINED = "not_joined", "Did Not Join"
        LEFT = "left", "Left the Job"

    application = models.OneToOneField(
        Application, on_delete=models.PROTECT, related_name="placement"
    )
    salary = models.PositiveIntegerField("Salary per year (₹)", null=True, blank=True)
    offer_date = models.DateField(default=timezone.localdate)
    joining_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.OFFERED, db_index=True
    )
    admin_note = models.TextField(blank=True, help_text="Only admin can see this.")

    class Meta:
        ordering = ["-offer_date", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(status__in=["joined", "left"])
                | models.Q(joining_date__isnull=False),
                name="placement_needs_joining_date",
                violation_error_message="Add the joining date before you use this status.",
            ),
            models.CheckConstraint(
                condition=models.Q(joining_date__isnull=True)
                | models.Q(joining_date__gte=models.F("offer_date")),
                name="placement_date_range",
                violation_error_message="Joining date cannot be before offer date.",
            ),
        ]

    def __str__(self):
        return f"{self.application} ({self.get_status_display()})"

    def clean(self):
        super().clean()
        if (
            self.application_id
            and self.application.status != Application.Status.SELECTED
        ):
            raise ValidationError(
                {"application": "Mark the candidate as selected first."}
            )
