from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LogoutView
from django.urls import path
from django.views.generic import TemplateView

from .registration_view import RegistrationView, confirm_registration
from .login_view import AccountLoginView


app_name = "accounts"

urlpatterns = [
    path("login/", AccountLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("register/", RegistrationView.as_view(), name="register"),
    path(
        "register/sent/",
        TemplateView.as_view(template_name="accounts/registration_sent.html"),
        name="registration_sent",
    ),
    path("register/confirm/<slug:proof>/", confirm_registration, name="confirm_registration"),
    path("settings/", login_required(TemplateView.as_view(template_name="accounts/settings.html")), name="settings"),
]
