from django.urls import path

from . import views

app_name = "staffing"

urlpatterns = [
    path(
        "company/hiring-requests/",
        views.ClientRequestsView.as_view(),
        name="client_requests",
    ),
    path(
        "company/hiring-requests/add/",
        views.ClientRequestAddView.as_view(),
        name="client_request_add",
    ),
    path(
        "company/hiring-requests/<int:pk>/",
        views.ClientRequestView.as_view(),
        name="client_request",
    ),
]
