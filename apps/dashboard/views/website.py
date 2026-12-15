"""Website: enquiries, page content and site settings."""
from django.views.generic import UpdateView

from apps.core.display import badge, choice, day, show_time
from apps.core.models import (
    Enquiry,
    Feature,
    HeroSection,
    MenuItem,
    ProcessStep,
    SiteSettings,
    Stat,
    Subscriber,
)

from ..forms import EnquiryForm
from .base import ContentSection, FormPage, Section


class EnquirySection(Section):
    model = Enquiry
    section = "enquiry"
    title = "Enquiries"
    one = "enquiry"
    about = "Messages from the contact form on your website."
    columns = [
        ("Name", "name"),
        ("About", choice("division")),
        ("Email", "email"),
        ("Phone", "phone"),
        ("Date", day("created_at")),
        ("Status", badge()),
    ]
    search_fields = ["name", "email", "phone", "message"]
    filters = ["status", "division"]
    edit_form = EnquiryForm
    can_add = False
    actions = {
        "contacted": {
            "label": "Mark contacted",
            "show": lambda enquiry: enquiry.status == Enquiry.Status.NEW,
            "change": {"status": Enquiry.Status.CONTACTED},
            "done": "marked as contacted.",
        }
    }

    def get_summary(self, enquiry):
        return [
            ("Email", enquiry.email),
            ("Phone", enquiry.phone or "-"),
            ("About", enquiry.get_division_display()),
            ("Date", show_time(enquiry.created_at)),
            ("Message", enquiry.message),
        ]


class SubscriberSection(Section):
    model = Subscriber
    section = "subscriber"
    title = "Newsletter emails"
    one = "email"
    about = "People who gave their email in the footer. Delete one if the person asks."
    columns = [("Email", "email"), ("Date", day("created_at"))]
    search_fields = ["email"]
    fields = ["email"]
    can_add = False


class MenuItemSection(ContentSection):
    model = MenuItem
    section = "menu_item"
    title = "Top menu"
    one = "menu link"
    about = "Links at the top of the website. Change the name or order, or hide one."
    columns = [
        ("Name", "label"),
        ("Page", choice("page")),
        ("Order", "display_order"),
    ]
    search_fields = ["label"]
    fields = [
        "label",
        "tagline",
        "button_text",
        "footer_button_text",
        "display_order",
        "is_active",
    ]
    can_add = False  # one link for each page, and the pages are in the code
    can_delete = False


class HeroContentSection(ContentSection):
    model = HeroSection
    section = "hero"
    title = "Top banners"
    one = "banner"
    about = "The big banner at the top of each page. Each division shows one."
    columns = [("Title", "title"), ("Page", choice("division"))]
    search_fields = ["title", "subtitle"]
    filters = ["division"]
    fields = [
        "division",
        "title",
        "subtitle",
        "image",
        "primary_button_text",
        "primary_button_link",
        "secondary_button_text",
        "secondary_button_link",
        "is_active",
    ]


class StatSection(ContentSection):
    model = Stat
    section = "stat"
    title = "Numbers"
    one = "number"
    about = "Numbers on the website, like “500+ Students Placed”. Use real numbers."
    columns = [
        ("Label", "label"),
        ("Value", "value"),
        ("Page", choice("division")),
        ("Order", "display_order"),
    ]
    search_fields = ["label", "value"]
    filters = ["division"]
    fields = ["division", "value", "label", "icon", "display_order", "is_active"]


class FeatureSection(ContentSection):
    model = Feature
    section = "feature"
    title = "Why choose us"
    one = "point"
    about = "Reasons to choose Dzaaai."
    columns = [
        ("Title", "title"),
        ("Page", choice("division")),
        ("Order", "display_order"),
    ]
    search_fields = ["title", "description"]
    filters = ["division"]
    fields = ["division", "title", "description", "icon", "display_order", "is_active"]


class ProcessSection(ContentSection):
    model = ProcessStep
    section = "process"
    title = "How we work"
    one = "step"
    about = "Steps of your work, like Understand, Source, Screen, Submit, Onboard."
    columns = [
        ("Step", "title"),
        ("Page", choice("division")),
        ("Order", "display_order"),
    ]
    search_fields = ["title", "description"]
    filters = ["division"]
    fields = ["division", "title", "description", "icon", "display_order", "is_active"]


class SettingsView(FormPage, UpdateView):
    """One page, because there is only one row."""

    model = SiteSettings
    section = "settings"
    title = "Site settings"
    one = "settings"
    about = "Your logo, contact details and social links. Visitors see these."
    template_name = "backend/settings.html"
    fields = [
        "site_name",
        "tagline",
        "logo",
        "favicon",
        "email",
        "phone",
        "whatsapp_number",
        "address",
        "map_url",
        "facebook_url",
        "instagram_url",
        "linkedin_url",
        "youtube_url",
        "login_text",
        "start_text",
        "footer_title",
        "footer_text",
        "newsletter_title",
        "newsletter_button",
        "newsletter_thanks",
        "privacy_text",
        "terms_text",
        "meta_description",
    ]

    def get_object(self, queryset=None):
        return SiteSettings.load()
