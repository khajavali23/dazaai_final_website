from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import DisplayModel, SlugModel, TimeStampedModel
from apps.core.validators import MaxFileSizeValidator


class Industry(DisplayModel, SlugModel):
    """An industry we serve. Example: IT, Banking, Healthcare."""

    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Icon name")

    class Meta(DisplayModel.Meta):
        verbose_name_plural = "Industries"


class StaffingService(DisplayModel, SlugModel):
    """A staffing service we offer. Example: Permanent, Contract, RPO."""

    short_description = models.CharField(
        max_length=250, blank=True, help_text="Shows on the service card."
    )
    description = models.TextField(blank=True, help_text="Shows on the service page.")
    icon = models.CharField(max_length=50, blank=True, help_text="Icon name")
    image = models.ImageField(
        upload_to="staffing/", blank=True, validators=[MaxFileSizeValidator(2)]
    )

    class Meta(DisplayModel.Meta):
        pass


class HiringRequest(TimeStampedModel):
    """A company asks us to find people."""

    class Status(models.TextChoices):
        NEW = "new", "New"
        UNDERSTAND = "understand", "Understand"
        SOURCE = "source", "Source"
        SCREEN = "screen", "Screen"
        SUBMIT = "submit", "Submit"
        ONBOARD = "onboard", "Onboard"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class WorkMode(models.TextChoices):
        OFFICE = "office", "Office"
        REMOTE = "remote", "Remote"
        HYBRID = "hybrid", "Hybrid"

    client = models.ForeignKey(
        "accounts.ClientProfile",
        on_delete=models.PROTECT,
        related_name="hiring_requests",
    )
    service = models.ForeignKey(
        StaffingService, on_delete=models.PROTECT, related_name="hiring_requests"
    )
    industry = models.ForeignKey(
        Industry,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="hiring_requests",
    )

    job_title = models.CharField(max_length=150, help_text="Example: Python Developer")
    positions = models.PositiveIntegerField(
        "Number of people", default=1, validators=[MinValueValidator(1)]
    )
    description = models.TextField(help_text="What will this person do?")
    skills_required = models.TextField(
        blank=True, help_text="Separate with commas. Example: Python, Django, SQL"
    )
    location = models.CharField(max_length=150, blank=True)
    work_mode = models.CharField(
        max_length=10, choices=WorkMode.choices, default=WorkMode.OFFICE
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
    needed_by = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.NEW, db_index=True
    )
    admin_note = models.TextField(blank=True, help_text="Only admin can see this.")

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(positions__gte=1),
                name="hiring_request_positions_at_least_1",
                violation_error_message="Number of people must be 1 or more.",
            ),
            models.CheckConstraint(
                condition=models.Q(max_experience__isnull=True)
                | models.Q(max_experience__gte=models.F("min_experience")),
                name="hiring_request_experience_range",
                violation_error_message=(
                    "Maximum experience cannot be less than minimum experience."
                ),
            ),
            models.CheckConstraint(
                condition=models.Q(min_salary__isnull=True)
                | models.Q(max_salary__isnull=True)
                | models.Q(max_salary__gte=models.F("min_salary")),
                name="hiring_request_salary_range",
                violation_error_message=(
                    "Maximum salary cannot be less than minimum salary."
                ),
            ),
        ]

    def __str__(self):
        return f"{self.job_title} x {self.positions}"
