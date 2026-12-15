from django.urls import path

from . import class_views, views

app_name = "training"

urlpatterns = [
    path("student/batches/", views.StudentBatchesView.as_view(), name="student_batches"),
    path(
        "student/batches/<int:pk>/",
        views.StudentBatchView.as_view(),
        name="student_batch",
    ),
    path(
        "student/batches/<int:pk>/join/",
        views.StudentJoinView.as_view(),
        name="student_join",
    ),
    path(
        "student/courses/",
        views.StudentEnrollmentsView.as_view(),
        name="student_enrollments",
    ),
    path(
        "student/courses/<int:pk>/",
        views.StudentEnrollmentView.as_view(),
        name="student_enrollment",
    ),
    path(
        "student/classes/",
        class_views.StudentClassesView.as_view(),
        name="student_classes",
    ),
    path(
        "student/classes/<int:pk>/",
        class_views.StudentClassView.as_view(),
        name="student_class",
    ),
    path(
        "student/classes/<int:pk>/progress/",
        class_views.StudentProgressView.as_view(),
        name="student_progress",
    ),
    path(
        "student/classes/<int:pk>/promise/",
        class_views.StudentPromiseView.as_view(),
        name="student_promise",
    ),
    path(
        "student/classes/<int:pk>/strike/",
        class_views.StudentStrikeView.as_view(),
        name="student_strike",
    ),
    path(
        "student/classes/<int:pk>/watched/",
        class_views.StudentWatchedView.as_view(),
        name="student_watched",
    ),
    path(
        "trainer/batches/<int:batch_pk>/classes/add/",
        class_views.TrainerClassAddView.as_view(),
        name="trainer_class_add",
    ),
    path(
        "trainer/classes/<int:pk>/",
        class_views.TrainerClassView.as_view(),
        name="trainer_class",
    ),
    path(
        "trainer/classes/<int:pk>/edit/",
        class_views.TrainerClassEditView.as_view(),
        name="trainer_class_edit",
    ),
    path(
        "trainer/classes/<int:pk>/attendance/",
        class_views.TrainerAttendanceView.as_view(),
        name="trainer_attendance",
    ),
    path("trainer/", views.TrainerHomeView.as_view(), name="trainer_home"),
    path(
        "trainer/batches/", views.TrainerBatchesView.as_view(), name="trainer_batches"
    ),
    path(
        "trainer/batches/<int:pk>/",
        views.TrainerBatchView.as_view(),
        name="trainer_batch",
    ),
]
