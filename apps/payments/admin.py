from django.contrib import admin

from .forms import NEXT_STATUSES, OfflinePaymentForm
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """
    Admin records offline payments here. Online payments are only for viewing.
    Nobody can delete a payment, so the money history is always complete.
    """

    form = OfflinePaymentForm
    list_display = [
        "id",
        "receipt_number",
        "paid_for",
        "amount",
        "method",
        "status",
        "paid_at",
    ]
    list_filter = ["status", "method", "paid_at"]
    search_fields = [
        "receipt_number",
        "reference_number",
        "razorpay_order_id",
        "razorpay_payment_id",
        "enrollment__student__user__email",
        "enrollment__student__user__first_name",
        "enrollment__student__user__last_name",
        "quote_request__name",
        "quote_request__project_title",
    ]
    date_hierarchy = "created_at"
    autocomplete_fields = ["enrollment", "quote_request"]
    list_select_related = [
        "enrollment__student__user",
        "enrollment__batch__course",
        "quote_request",
    ]
    fieldsets = [
        ("Payment for", {"fields": ["enrollment", "quote_request"]}),
        (
            "Money",
            {"fields": ["amount", "method", "reference_number", "status", "paid_at"]},
        ),
        ("Note", {"fields": ["note"]}),
        (
            "Filled by the system",
            {
                "fields": [
                    "receipt_number",
                    "recorded_by",
                    "razorpay_order_id",
                    "razorpay_payment_id",
                    "created_at",
                ]
            },
        ),
    ]
    system_fields = [
        "receipt_number",
        "recorded_by",
        "razorpay_order_id",
        "razorpay_payment_id",
        "created_at",
    ]
    money_fields = [
        "enrollment",
        "quote_request",
        "amount",
        "method",
        "reference_number",
        "paid_at",
    ]

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return self.system_fields
        is_online = obj.method == Payment.Method.RAZORPAY
        if is_online or obj.status not in NEXT_STATUSES:
            return [*self.system_fields, *self.money_fields, "status"]
        if obj.status == Payment.Status.PAID:
            return [*self.system_fields, *self.money_fields]
        return self.system_fields

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        if not change:
            obj.recorded_by = request.user
        super().save_model(request, obj, form, change)
