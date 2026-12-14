from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path(
        "student/payments/",
        views.StudentPaymentsView.as_view(),
        name="student_payments",
    ),
    path("receipts/<int:pk>/", views.MyReceiptView.as_view(), name="receipt"),
    path("pay/course/<int:pk>/", views.PayCourseView.as_view(), name="pay_course"),
    path("pay/quote/<int:pk>/", views.PayQuoteView.as_view(), name="pay_quote"),
    path("pay/<int:pk>/", views.CheckoutView.as_view(), name="checkout"),
    path("pay/<int:pk>/done/", views.CheckoutDoneView.as_view(), name="checkout_done"),
    path("webhooks/razorpay/", views.WebhookView.as_view(), name="webhook"),
]
