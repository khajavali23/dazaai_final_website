"""Digital Services: categories, services, portfolio and quote requests."""
from django.db.models import Count

from apps.core.display import badge, day, money
from apps.core.utils import rupees
from apps.services.models import (
    DigitalService,
    PortfolioItem,
    QuoteRequest,
    ServiceCategory,
)

from ..display import add_link
from .base import ContentSection, Section
from .training import payments_table


class ServiceCategorySection(ContentSection):
    model = ServiceCategory
    queryset = ServiceCategory.objects.annotate(service_count=Count("services"))
    section = "service_category"
    title = "Service categories"
    one = "service category"
    about = "Groups of services, like Web Development or Video Creation."
    columns = [
        ("Name", "name"),
        ("Services", "service_count"),
        ("Order", "display_order"),
    ]
    search_fields = ["name"]
    fields = ["name", "description", "icon", "display_order", "is_active"]


class ServiceSection(ContentSection):
    model = DigitalService
    queryset = DigitalService.objects.select_related("category")
    section = "service"
    title = "Services"
    one = "service"
    about = "What you build for clients, with price and delivery time."
    columns = [
        ("Name", "name"),
        ("Category", "category"),
        ("Starting price", money("starting_price")),
        ("Delivery", "delivery_time"),
    ]
    search_fields = ["name", "short_description", "category__name"]
    filters = ["category"]
    fields = [
        "name",
        "category",
        "short_description",
        "description",
        "features",
        "icon",
        "image",
        "starting_price",
        "price_note",
        "delivery_time",
        "display_order",
        "is_featured",
        "is_active",
    ]
    needs = [(ServiceCategory, "service_category", "Add a service category first.")]


class PortfolioSection(ContentSection):
    model = PortfolioItem
    queryset = PortfolioItem.objects.select_related("service")
    section = "portfolio"
    title = "Portfolio"
    one = "project"
    about = "Finished projects that visitors can see."
    columns = [
        ("Project", "name"),
        ("Service", "service"),
        ("Client", "client_name"),
        ("Completed", day("completed_on")),
    ]
    search_fields = ["name", "client_name", "technologies"]
    filters = ["service"]
    fields = [
        "name",
        "service",
        "client_name",
        "description",
        "image",
        "project_url",
        "technologies",
        "completed_on",
        "display_order",
        "is_featured",
        "is_active",
    ]
    needs = [(DigitalService, "service", "Add a service first.")]


class QuoteSection(Section):
    model = QuoteRequest
    queryset = QuoteRequest.objects.select_related("service")
    section = "quote"
    title = "Quote requests"
    one = "quote request"
    about = "People who want a price. Add your price, then change it to Quote Sent."
    columns = [
        ("Project", "project_title"),
        ("Name", "name"),
        ("Phone", "phone"),
        ("Service", "service"),
        ("Our price", money("quoted_amount")),
        ("Status", badge()),
    ]
    search_fields = ["project_title", "name", "email", "phone", "company_name"]
    filters = ["status", "service"]
    fields = [
        "service",
        "client",
        "name",
        "email",
        "phone",
        "company_name",
        "project_title",
        "description",
        "budget",
        "needed_by",
        "attachment",
        "quoted_amount",
        "quote_message",
        "status",
        "admin_note",
    ]
    needs = [(DigitalService, "service", "Add a service first.")]
    delete_hint = "You can change its status to Cancelled."

    def get_summary(self, quote):
        return [
            ("Our price", rupees(quote.total_fee)),
            ("Paid", rupees(quote.paid_amount)),
            ("Balance", rupees(quote.balance)),
        ]

    def get_related(self, quote):
        add = None
        if quote.quoted_amount:
            add = ("Record a payment", add_link("payment", quote_request=quote.pk))
        return [payments_table(quote, add)]
