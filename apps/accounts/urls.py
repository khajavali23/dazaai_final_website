from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("account/", views.HomeView.as_view(), name="home"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("signup/", views.ChooseAccountView.as_view(), name="signup"),
    path("signup/student/", views.StudentSignUpView.as_view(), name="student_signup"),
    path("signup/company/", views.ClientSignUpView.as_view(), name="client_signup"),
    path(
        "password/change/", views.PasswordChangeView.as_view(), name="password_change"
    ),
    path("password/reset/", views.PasswordResetView.as_view(), name="password_reset"),
    path(
        "password/reset/sent/",
        views.PasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "password/reset/<uidb64>/<token>/",
        views.PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "password/reset/done/",
        views.PasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    path("student/", views.StudentHomeView.as_view(), name="student_home"),
    path("student/profile/", views.StudentProfileView.as_view(), name="student_profile"),
    path("company/", views.ClientHomeView.as_view(), name="client_home"),
    path("company/profile/", views.ClientProfileView.as_view(), name="client_profile"),
    path("trainer/profile/", views.TrainerProfileView.as_view(), name="trainer_profile"),
    path("files/<path:name>", views.PrivateFileView.as_view(), name="private_file"),
]
