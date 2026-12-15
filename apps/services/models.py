from decimal import Decimal

from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models

from apps.core.models import DisplayModel, SlugModel, TimeStampedModel
from apps.core.storage import private_storage
from apps.core.uploads import random_name
from apps.core.validators import MaxFileSizeValidator, phone_validator
from apps.payments.mixins import PayableMixin


def quote_file_path(instance, filename):
    return random_name("quote_files", filename)


# ---------- Website content ----------


# The Services page draws one of these screens for each service. A word in the name
# or in the category decides. Everything else is shown as a website.
SCREEN_WORDS = {
    "shop": {"commerce", "ecommerce", "shop", "store"},
    "phone": {"app", "apps"},
    "film": {"video", "videos", "film", "films", "reel", "reels", "animation"},
}


class ServiceCategory(DisplayModel, SlugModel):
    """A group of services. Example: Web Development, Video Creation."""

    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Icon name")

    class Meta(DisplayModel.Meta):
        verbose_name_plural = "Service categories"


class DigitalService(DisplayModel, SlugModel):
    """A service we sell. Example: E-commerce Website."""

    category = models.ForeignKey(
        ServiceCategory, on_delete=models.PROTECT, related_name="services"
    )
    short_description = models.CharField(
        max_length=250, blank=True, help_text="Shows on the service card."
    )
    description = models.TextField(blank=True, help_text="Shows on the service page.")
    features = models.TextField(
        "What is included", blank=True, help_text="Write one point on each line."
    )
    icon = models.CharField(max_length=50, blank=True, help_text="Icon name")
    image = models.ImageField(
        upload_to="services/", blank=True, validators=[MaxFileSizeValidator(2)]
    )
    starting_price = models.DecimalField(
        "Starting price (₹)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text="Leave empty to show 'Contact us for price'.",
    )
    price_note = models.CharField(
        max_length=50, blank=True, help_text="Example: per video, per month"
    )
    delivery_time = models.CharField(
        max_length=50, blank=True, help_text="Example: 2 to 4 weeks"
    )
    is_featured = models.BooleanField(
        default=False, help_text="Tick to show it on the home page."
    )

    class Meta(DisplayModel.Meta):
        constraints = [
            models.CheckConstraint(
                condition=models.Q(starting_price__isnull=True)
                | models.Q(starting_price__gte=0),
                name="service_price_not_negative",
                violation_error_message="Price cannot be less than 0.",
            )
        ]

    @property
    def screen(self):
        """Which screen the Services page draws: website, shop, phone or film."""
        for text in (self.slug, self.category.slug):
            words = set(text.split("-"))
            for screen, names in SCREEN_WORDS.items():
                if words & names:
                    return screen
        return "website"


class PortfolioItem(DisplayModel, SlugModel):
    """A finished project that we show to visitors."""

    service = models.ForeignKey(
        DigitalService, on_delete=models.PROTECT, related_name="portfolio_items"
    )
    client_name = models.CharField(
        max_length=150,
        blank=True,
        help_text="Shows on the website. Ask the client before you add it.",
    )
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to="portfolio/", blank=True, validators=[MaxFileSizeValidator(3)]
    )
    project_url = models.URLField(
        "Project link", blank=True, help_text="Website, app or video link."
    )
    technologies = models.CharField(
        max_length=250, blank=True, help_text="Example: Django, PostgreSQL"
    )
    completed_on = models.DateField(null=True, blank=True)
    is_featured = models.BooleanField(
        default=False, help_text="Tick to show it on the home page."
    )

    class Meta(DisplayModel.Meta):
        pass


# ---------- Requests from clients ----------


class QuoteRequest(PayableMixin, TimeStampedModel):
    """Someone asks for a price for their project. Login is not needed."""

    class Status(models.TextChoices):
        NEW = "new", "New"
        REVIEWING = "reviewing", "Reviewing"
        QUOTED = "quoted", "Quote Sent"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    service = models.ForeignKey(
        DigitalService, on_delete=models.PROTECT, related_name="quote_requests"
    )
    client = models.ForeignKey(
        "accounts.ClientProfile",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="quote_requests",
        help_text="Filled only if the person was logged in as a client.",
    )
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=16, validators=[phone_validator])
    company_name = models.CharField(max_length=200, blank=True)

    project_title = models.CharField(max_length=200)
    description = models.TextField(max_length=5000, help_text="Tell us what you need.")
    budget = models.DecimalField(
        "Your budget (₹)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    needed_by = models.DateField(null=True, blank=True)
    attachment = models.FileField(
        upload_to=quote_file_path,
        storage=private_storage,
        blank=True,
        validators=[
            FileExtensionValidator(
                [
                    "pdf", "doc", "docx", "ppt", "pptx", "xls", "xlsx",
                    "jpg", "jpeg", "png", "zip",
                ]
            ),
            MaxFileSizeValidator(10),
        ],
        help_text="Optional. Up to 10 MB.",
    )

    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.NEW, db_index=True
    )
    quoted_amount = models.DecimalField(
        "Our price (₹)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
    )
    quote_message = models.TextField(
        blank=True, help_text="The client can see this. Example: what the price includes."
    )
    admin_note = models.TextField(blank=True, help_text="Only admin can see this.")

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quoted_amount__isnull=True)
                | models.Q(quoted_amount__gte=1),
                name="quote_amount_at_least_1",
                violation_error_message="Our price must be ₹1 or more.",
            ),
            models.CheckConstraint(
                condition=~models.Q(
                    status__in=["quoted", "accepted", "in_progress", "completed"]
                )
                | models.Q(quoted_amount__isnull=False),
                name="quote_needs_amount",
                violation_error_message="Add our price before you use this status.",
            ),
        ]

    def __str__(self):
        return f"{self.project_title} - {self.name}"

    @property
    def total_fee(self):
        """Our price. It is 0 until admin sends a quote."""
        return self.quoted_amount or Decimal("0")
