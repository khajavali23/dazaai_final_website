"""Pages of the public website."""
from django.urls import path

from .views import PageView

app_name = "core"

# The names are the same as MenuItem.Page.
urlpatterns = [
    path("", PageView.as_view(page="home"), name="home"),
    path("staffing/", PageView.as_view(page="staffing"), name="staffing"),
    path("training/", PageView.as_view(page="training"), name="training"),
    path("services/", PageView.as_view(page="services"), name="services"),
    path("jobs/", PageView.as_view(page="jobs"), name="jobs"),
    path("about/", PageView.as_view(page="about"), name="about"),
    path("contact/", PageView.as_view(page="contact"), name="contact"),
]
