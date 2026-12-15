from django.urls import path

from .views import auth, home, payments, people, services, staffing, training, website
from .views.base import ActionPage, AddPage, DeletePage, EditPage, ListPage, TogglePage

app_name = "dashboard"

# (text in the URL, section)
SECTIONS = [
    # Training Institute
    ("course-categories", training.CategorySection),
    ("courses", training.CourseSection),
    ("batches", training.BatchSection),
    ("classes", training.ClassSection),
    ("demo-bookings", training.DemoSection),
    ("enrolments", training.EnrollmentSection),
    ("training-services", training.TrainingServiceSection),
    # Staffing Company
    ("staffing-services", staffing.StaffingServiceSection),
    ("industries", staffing.IndustrySection),
    ("hiring-requests", staffing.HiringSection),
    ("jobs", staffing.JobSection),
    ("applications", staffing.ApplicationSection),
    ("interviews", staffing.InterviewSection),
    ("placements", staffing.PlacementSection),
    # Digital Services
    ("service-categories", services.ServiceCategorySection),
    ("services", services.ServiceSection),
    ("portfolio", services.PortfolioSection),
    ("quote-requests", services.QuoteSection),
    # People
    ("students", people.StudentSection),
    ("companies", people.ClientSection),
    ("trainers", people.TrainerSection),
    ("admins", people.AdminSection),
    # Money
    ("payments", payments.PaymentSection),
    # Website
    ("enquiries", website.EnquirySection),
    ("newsletter", website.SubscriberSection),
    ("top-menu", website.MenuItemSection),
    ("banners", website.HeroContentSection),
    ("numbers", website.StatSection),
    ("why-choose-us", website.FeatureSection),
    ("how-we-work", website.ProcessSection),
]


def section_urls(url, section):
    """Make the list, add, edit, delete, show/hide and quick button pages."""
    pages = [("list", "", ListPage), ("edit", "<int:pk>/edit/", EditPage)]
    if section.can_add:
        pages.append(("add", "add/", AddPage))
    if section.can_delete:
        pages.append(("delete", "<int:pk>/delete/", DeletePage))
    if section.can_toggle:
        pages.append(("toggle", "<int:pk>/toggle/", TogglePage))
    if section.actions:
        pages.append(("action", "<int:pk>/do/<slug:action>/", ActionPage))

    urls = []
    for name, end, page in pages:
        # Example: CourseSection + ListPage = the course list page
        parts = [section, page]
        if name in section.page_mixins:
            parts.insert(0, section.page_mixins[name])
        view = type(f"{section.__name__}{page.__name__}", tuple(parts), {})
        urls.append(
            path(f"{url}/{end}", view.as_view(), name=f"{section.section}_{name}")
        )
    return urls


urlpatterns = [
    path("", home.HomeView.as_view(), name="home"),
    path("login/", auth.AdminLoginView.as_view(), name="login"),
    path("logout/", auth.AdminLogoutView.as_view(), name="logout"),
    path("site-settings/", website.SettingsView.as_view(), name="settings_list"),
    path(
        "payments/<int:pk>/receipt/",
        payments.ReceiptView.as_view(),
        name="payment_receipt",
    ),
]
for url, section in SECTIONS:
    urlpatterns += section_urls(url, section)
