"""Pages of the public website."""
from django.urls import path

from .views import ContactView, LegalView, NewsletterView, PageView

app_name = "core"

# The names are the same as MenuItem.Page.
urlpatterns = [
    path("", PageView.as_view(page="home"), name="home"),
    path("staffing/", PageView.as_view(page="staffing"), name="staffing"),
    path("training/", PageView.as_view(page="training"), name="training"),
    path("services/", PageView.as_view(page="services"), name="services"),
    path("jobs/", PageView.as_view(page="jobs"), name="jobs"),
    path("about/", PageView.as_view(page="about"), name="about"),
    path("contact/", ContactView.as_view(), name="contact"),
    path("newsletter/", NewsletterView.as_view(), name="newsletter"),
    path(
        "privacy/",
        LegalView.as_view(title="Privacy", field="privacy_text"),
        name="privacy",
    ),
    path("terms/", LegalView.as_view(title="Terms", field="terms_text"), name="terms"),
]
