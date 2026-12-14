from django.urls import path

from . import views

app_name = "placements"

urlpatterns = [
    path("student/jobs/", views.StudentJobsView.as_view(), name="student_jobs"),
    path("student/jobs/<slug:slug>/", views.StudentJobView.as_view(), name="student_job"),
    path(
        "student/jobs/<slug:slug>/apply/",
        views.StudentApplyView.as_view(),
        name="student_apply",
    ),
    path(
        "student/applications/",
        views.StudentApplicationsView.as_view(),
        name="student_applications",
    ),
    path(
        "student/applications/<int:pk>/",
        views.StudentApplicationView.as_view(),
        name="student_application",
    ),
    path(
        "student/applications/<int:pk>/withdraw/",
        views.StudentWithdrawView.as_view(),
        name="student_withdraw",
    ),
    path("company/jobs/", views.ClientJobsView.as_view(), name="client_jobs"),
    path("company/jobs/add/", views.ClientJobAddView.as_view(), name="client_job_add"),
    path(
        "company/jobs/<int:pk>/edit/",
        views.ClientJobEditView.as_view(),
        name="client_job_edit",
    ),
    path(
        "company/candidates/",
        views.ClientCandidatesView.as_view(),
        name="client_candidates",
    ),
    path(
        "company/candidates/<int:pk>/",
        views.ClientCandidateView.as_view(),
        name="client_candidate",
    ),
]
