from django.contrib import admin

from apps.core.utils import rupees

from .models import DigitalService, PortfolioItem, QuoteRequest, ServiceCategory


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "display_order", "is_active"]
    list_editable = ["display_order", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(DigitalService)
class DigitalServiceAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "category",
        "starting_price",
        "delivery_time",
        "is_featured",
        "display_order",
        "is_active",
    ]
    list_editable = ["starting_price", "is_featured", "display_order", "is_active"]
    list_filter = ["category", "is_featured", "is_active"]
    search_fields = ["name", "short_description"]
    prepopulated_fields = {"slug": ["name"]}
    list_select_related = ["category"]


@admin.register(PortfolioItem)
class PortfolioItemAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "service",
        "client_name",
        "completed_on",
        "is_featured",
        "display_order",
        "is_active",
    ]
    list_editable = ["is_featured", "display_order", "is_active"]
    list_filter = ["service", "is_featured", "is_active"]
    search_fields = ["name", "client_name", "technologies"]
    prepopulated_fields = {"slug": ["name"]}
    autocomplete_fields = ["service"]
    list_select_related = ["service"]


@admin.register(QuoteRequest)
class QuoteRequestAdmin(admin.ModelAdmin):
    list_display = [
        "project_title",
        "name",
        "phone",
        "service",
        "quoted_amount",
        "status",
        "created_at",
    ]
    list_filter = ["status", "service"]
    search_fields = ["project_title", "name", "email", "phone", "company_name"]
    date_hierarchy = "created_at"
    autocomplete_fields = ["service", "client"]
    list_select_related = ["service"]
    readonly_fields = ["paid", "left_to_pay", "created_at"]
    fieldsets = [
        ("Person", {"fields": ["name", "email", "phone", "company_name", "client"]}),
        (
            "Project",
            {
                "fields": [
                    "service",
                    "project_title",
                    "description",
                    "budget",
                    "needed_by",
                    "attachment",
                ]
            },
        ),
        (
            "Our quote",
            {
                "fields": [
                    "status",
                    "quoted_amount",
                    "quote_message",
                    "paid",
                    "left_to_pay",
                ]
            },
        ),
        ("Our work", {"fields": ["admin_note", "created_at"]}),
    ]

    @admin.display(description="Paid")
    def paid(self, quote):
        return rupees(quote.paid_amount) if quote.pk else "-"

    @admin.display(description="Balance")
    def left_to_pay(self, quote):
        return rupees(quote.balance) if quote.pk else "-"
