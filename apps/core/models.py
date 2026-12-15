from urllib.parse import urlencode

from django.core.validators import RegexValidator
from django.db import models
from django.utils.text import slugify

from .validators import MaxFileSizeValidator, phone_validator

link_validator = RegexValidator(
    regex=r"^(/|#|https?://|mailto:|tel:)",
    message="Start the link with /, #, https://, mailto: or tel:",
)


class Division(models.TextChoices):
    """Which part of Dzaaai the content belongs to."""

    MAIN = "main", "Main Website"
    STAFFING = "staffing", "Staffing"
    TRAINING = "training", "Training"
    SERVICES = "services", "Digital Services"
    JOBS = "jobs", "Jobs"
    ABOUT = "about", "About"
    CONTACT = "contact", "Contact"


# ---------- Base models (no tables) ----------


class TimeStampedModel(models.Model):
    """Adds created and updated time to every model that uses it."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class DisplayQuerySet(models.QuerySet):
    def active(self):
        """Only the items that admin wants to show on the website."""
        return self.filter(is_active=True)


class DisplayModel(TimeStampedModel):
    """For website content that admin can hide and put in order."""

    display_order = models.PositiveSmallIntegerField(
        default=0, help_text="Smaller numbers show first."
    )
    is_active = models.BooleanField(
        default=True, help_text="Untick to hide it from the website."
    )

    objects = DisplayQuerySet.as_manager()

    class Meta:
        abstract = True
        ordering = ["display_order", "id"]


class SlugModel(models.Model):
    """Gives a name and a clean URL text. Example: "Bulk Hiring" -> bulk-hiring."""

    name = models.CharField(max_length=150, unique=True)
    slug = models.SlugField(
        max_length=170,
        unique=True,
        blank=True,
        help_text="Leave empty to create it from the name.",
    )

    class Meta:
        abstract = True

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._make_slug()
        super().save(*args, **kwargs)

    def _make_slug(self):
        """Create a slug that no other row is using."""
        base = slugify(self.name) or "item"
        slug = base
        number = 2
        while type(self).objects.filter(slug=slug).exists():
            slug = f"{base}-{number}"
            number += 1
        return slug


# ---------- Website content ----------


class SiteSettings(TimeStampedModel):
    """Logo, contact details and social links. Only one row exists."""

    site_name = models.CharField(max_length=100, default="Dzaaai")
    tagline = models.CharField(max_length=200, blank=True)
    logo = models.ImageField(
        upload_to="site/", blank=True, validators=[MaxFileSizeValidator(2)]
    )
    favicon = models.ImageField(
        upload_to="site/", blank=True, validators=[MaxFileSizeValidator(1)]
    )

    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=16, blank=True, validators=[phone_validator])
    whatsapp_number = models.CharField(
        max_length=16, blank=True, validators=[phone_validator]
    )
    address = models.TextField(blank=True)
    map_url = models.URLField("Google Maps link", max_length=500, blank=True)

    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)

    login_text = models.CharField(
        "Login button text", max_length=30, default="Login"
    )
    start_text = models.CharField(
        "Sign up button text", max_length=30, default="Get Started"
    )

    footer_title = models.CharField(
        "Footer big title", max_length=80, default="Let's build something together"
    )
    footer_text = models.CharField(
        max_length=300, blank=True, help_text="One or two lines about your company."
    )
    newsletter_title = models.CharField(
        max_length=80,
        blank=True,
        default="Get new courses and jobs by email",
        help_text="Leave empty to hide the email box.",
    )
    newsletter_button = models.CharField(
        "Newsletter button text", max_length=30, default="Join"
    )
    newsletter_thanks = models.CharField(
        "Newsletter thank you message",
        max_length=120,
        default="Thank you. You are on the list.",
    )
    privacy_text = models.TextField(
        "Privacy policy", blank=True, help_text="Leave empty to hide the page."
    )
    terms_text = models.TextField(
        "Terms and conditions", blank=True, help_text="Leave empty to hide the page."
    )
    meta_description = models.CharField(
        max_length=160, blank=True, help_text="Short text for Google search results."
    )

    class Meta:
        verbose_name = "Site settings"
        verbose_name_plural = "Site settings"

    def __str__(self):
        return self.site_name

    def save(self, *args, **kwargs):
        self.pk = 1  # always the same row
        super().save(*args, **kwargs)

    @property
    def phone_text(self):
        """Easy to read: +919876543210 becomes +91 98765 43210."""
        digits = self.phone.removeprefix("+91")
        if len(digits) != 10:
            return self.phone
        start = "+91 " if self.phone.startswith("+91") else ""
        return f"{start}{digits[:5]} {digits[5:]}"

    @property
    def whatsapp_url(self):
        """WhatsApp needs the country code. Without one, we use India."""
        number = self.whatsapp_number.lstrip("+")
        if len(number) == 10:
            number = f"91{number}"
        return f"https://wa.me/{number}" if number else ""

    @property
    def map_link(self):
        """The Google Maps link from admin. Without one, we search for the address."""
        if self.map_url or not self.address:
            return self.map_url
        query = urlencode({"api": 1, "query": self.map_query})
        return f"https://www.google.com/maps/search/?{query}"

    @property
    def map_embed(self):
        """The map inside our page. It follows the address."""
        query = urlencode({"q": self.map_query, "output": "embed"})
        return f"https://www.google.com/maps?{query}" if self.address else ""

    @property
    def map_query(self):
        return ", ".join(line.strip(" ,") for line in self.address.splitlines() if line.strip())

    @classmethod
    def load(cls):
        """Get the settings row. Create it the first time."""
        return cls.objects.get_or_create(pk=1)[0]


class MenuItem(DisplayModel):
    """One link in the top menu of the website. The first rows come from a migration."""

    class Page(models.TextChoices):
        HOME = "home", "Home"
        STAFFING = "staffing", "Staffing"
        TRAINING = "training", "Training"
        SERVICES = "services", "Services"
        JOBS = "jobs", "Jobs"
        ABOUT = "about", "About"
        CONTACT = "contact", "Contact"

    page = models.CharField(max_length=10, choices=Page.choices, unique=True)
    label = models.CharField(max_length=30, help_text="The name that visitors see.")
    tagline = models.CharField(
        max_length=150, blank=True, help_text="One line. It shows in the big dropdown."
    )
    button_text = models.CharField(
        max_length=30,
        blank=True,
        help_text="The button on the home page. Only for Staffing, Training and Services.",
    )
    footer_button_text = models.CharField(
        max_length=20,
        blank=True,
        help_text="One short word for the big footer button. Only for Staffing, Training and Services.",
    )

    def __str__(self):
        return self.label


class HeroSection(TimeStampedModel):
    """The big banner at the top of a page."""

    division = models.CharField(max_length=10, choices=Division.choices)
    title = models.CharField(max_length=200)
    subtitle = models.TextField(blank=True)
    image = models.ImageField(
        upload_to="hero/", blank=True, validators=[MaxFileSizeValidator(3)]
    )
    primary_button_text = models.CharField(max_length=50, blank=True)
    primary_button_link = models.CharField(
        max_length=300, blank=True, validators=[link_validator]
    )
    secondary_button_text = models.CharField(max_length=50, blank=True)
    secondary_button_link = models.CharField(
        max_length=300, blank=True, validators=[link_validator]
    )
    is_active = models.BooleanField(default=True)

    objects = DisplayQuerySet.as_manager()

    class Meta:
        ordering = ["division", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["division"],
                condition=models.Q(is_active=True),
                name="one_active_hero_per_division",
                violation_error_message=(
                    "This division already has an active hero. Turn that one off first."
                ),
            )
        ]

    def __str__(self):
        return f"{self.get_division_display()}: {self.title}"


class Stat(DisplayModel):
    """A number on the website. Example: 500+ Students Placed."""

    division = models.CharField(
        max_length=10, choices=Division.choices, default=Division.MAIN
    )
    value = models.CharField(max_length=20, help_text="Example: 500+")
    label = models.CharField(max_length=100, help_text="Example: Students Placed")
    icon = models.CharField(max_length=50, blank=True, help_text="Icon name")

    def __str__(self):
        return f"{self.value} {self.label}"


class Feature(DisplayModel):
    """One "Why choose us" point."""

    division = models.CharField(
        max_length=10, choices=Division.choices, default=Division.MAIN
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Icon name")

    def __str__(self):
        return self.title


class ProcessStep(DisplayModel):
    """One step of how we work. Example: Understand, Source, Screen."""

    division = models.CharField(max_length=10, choices=Division.choices)
    title = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Icon name")

    class Meta(DisplayModel.Meta):
        ordering = ["division", "display_order", "id"]

    def __str__(self):
        return f"{self.get_division_display()}: {self.title}"


# ---------- Messages from visitors ----------


class Enquiry(TimeStampedModel):
    """A message from the contact form."""

    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        CLOSED = "closed", "Closed"

    division = models.CharField(
        "Enquiry about",
        max_length=10,
        choices=Division.choices,
        default=Division.MAIN,
    )
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=16, blank=True, validators=[phone_validator])
    message = models.TextField(max_length=2000)

    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.NEW, db_index=True
    )
    admin_note = models.TextField(blank=True, help_text="Only admin can see this.")

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Enquiries"

    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"


class Subscriber(TimeStampedModel):
    """An email from the newsletter box in the footer."""

    email = models.EmailField(
        unique=True, error_messages={"unique": "This email is already on the list."}
    )

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        self.email = self.email.lower()  # Ravi@x.com and ravi@x.com are the same
        super().save(*args, **kwargs)
