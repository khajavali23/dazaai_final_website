from django.contrib import admin
from django.shortcuts import redirect
from django.urls import reverse

from .models import (
    Enquiry,
    Feature,
    HeroSection,
    MenuItem,
    ProcessStep,
    SiteSettings,
    Stat,
    Subscriber,
)

admin.site.site_header = "Dzaaai Admin"
admin.site.site_title = "Dzaaai Admin"
admin.site.index_title = "Manage your website"


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    """There is only one row, so we open it directly."""

    fieldsets = [
        ("Brand", {"fields": ["site_name", "tagline", "logo", "favicon"]}),
        (
            "Contact",
            {"fields": ["email", "phone", "whatsapp_number", "address", "map_url"]},
        ),
        (
            "Social links",
            {"fields": ["facebook_url", "instagram_url", "linkedin_url", "youtube_url"]},
        ),
        ("Header buttons", {"fields": ["login_text", "start_text"]}),
        (
            "Footer",
            {
                "fields": [
                    "footer_title",
                    "footer_text",
                    "newsletter_title",
                    "newsletter_button",
                    "newsletter_thanks",
                ]
            },
        ),
        ("Legal pages", {"fields": ["privacy_text", "terms_text"]}),
        ("Google", {"fields": ["meta_description"]}),
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        site = SiteSettings.load()
        return redirect(reverse("admin:core_sitesettings_change", args=[site.pk]))


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ["label", "page", "display_order", "is_active"]
    list_editable = ["display_order", "is_active"]


@admin.register(HeroSection)
class HeroSectionAdmin(admin.ModelAdmin):
    list_display = ["title", "division", "is_active", "updated_at"]
    list_filter = ["division", "is_active"]
    search_fields = ["title", "subtitle"]


@admin.register(Stat)
class StatAdmin(admin.ModelAdmin):
    list_display = ["label", "value", "division", "display_order", "is_active"]
    list_editable = ["value", "display_order", "is_active"]
    list_filter = ["division", "is_active"]
    search_fields = ["label"]


@admin.register(Feature)
class FeatureAdmin(admin.ModelAdmin):
    list_display = ["title", "division", "display_order", "is_active"]
    list_editable = ["display_order", "is_active"]
    list_filter = ["division", "is_active"]
    search_fields = ["title", "description"]


@admin.register(ProcessStep)
class ProcessStepAdmin(admin.ModelAdmin):
    list_display = ["title", "division", "display_order", "is_active"]
    list_editable = ["display_order", "is_active"]
    list_filter = ["division", "is_active"]
    search_fields = ["title", "description"]


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    """Visitors write enquiries. Admin only changes the status and note."""

    list_display = ["name", "division", "email", "phone", "status", "created_at"]
    list_editable = ["status"]
    list_filter = ["status", "division", "created_at"]
    search_fields = ["name", "email", "phone", "message"]
    date_hierarchy = "created_at"
    readonly_fields = ["division", "name", "email", "phone", "message", "created_at"]
    fieldsets = [
        (
            "Message",
            {
                "fields": [
                    "division",
                    "name",
                    "email",
                    "phone",
                    "message",
                    "created_at",
                ]
            },
        ),
        ("Our work", {"fields": ["status", "admin_note"]}),
    ]

    def has_add_permission(self, request):
        return False


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ["email", "created_at"]
    search_fields = ["email"]
    date_hierarchy = "created_at"
