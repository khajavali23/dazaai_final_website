"""One device at a time for students. A new login closes the old one."""
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.signals import user_logged_in
from django.shortcuts import redirect
from django.utils.crypto import get_random_string

KEY = "device_key"


def remember_device(sender, request, user, **kwargs):
    if user.is_student:
        user.device_key = request.session[KEY] = get_random_string(32)
        user.save(update_fields=["device_key"])


user_logged_in.connect(remember_device, dispatch_uid="one_device")


class OneDeviceMiddleware:
    """Logs a student out when the same account logged in on another device."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if (
            user.is_authenticated
            and user.is_student
            and user.device_key
            and request.session.get(KEY) != user.device_key
        ):
            logout(request)
            messages.error(
                request,
                "You were logged out, because your account was opened on another "
                "device. If it was not you, please change your password.",
            )
            return redirect("accounts:login")
        return self.get_response(request)
