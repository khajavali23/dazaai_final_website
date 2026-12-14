"""Admin login and logout."""
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect
from django.urls import reverse_lazy

from ..forms import AdminLoginForm


class AdminLoginView(LoginView):
    template_name = "backend/login.html"
    authentication_form = AdminLoginForm
    next_page = reverse_lazy("dashboard:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_admin:
            return redirect("dashboard:home")
        return super().dispatch(request, *args, **kwargs)


class AdminLogoutView(LogoutView):
    next_page = reverse_lazy("dashboard:login")
