from django.conf import settings
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.db import DatabaseError
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.views.generic import FormView

from ...core.domain.registration import RegistrationConflict
from ...core.services.registration_service import RegistrationService
from ..db.account_impl import DjangoRegistrationRepository
from ..forms import RegistrationForm
from ..mail import send_registration_confirmation


# hash password with Django's default password hasher, which is currently PBKDF2 with SHA256
registration = RegistrationService(DjangoRegistrationRepository(), make_password)


class RegistrationView(FormView):
    form_class = RegistrationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:registration_sent")

    def form_valid(self, form):
        try:
            if not settings.ACCOUNT_EMAIL_ENABLED:
                raise OSError("Account email is disabled.")
            registration.submit_registration(**form.cleaned_data, send_confirmation=self._send_confirmation)
        except RegistrationConflict as error:
            message = {
                "username": "Этот логин уже занят. Выберите другой.",
                "email": "Этот email уже используется. Укажите другой адрес.",
            }[error.field]
            form.add_error(error.field, message)
            return self.form_invalid(form)
        except (OSError, DatabaseError) as error:
            if isinstance(error, OSError):
                form.add_error(None, "Не удалось отправить письмо. Попробуйте ещё раз.")
            else:
                form.add_error(None, "Не удалось сохранить заявку. Попробуйте ещё раз.")
            return self.render_to_response(self.get_context_data(form=form), status=503)
        return super().form_valid(form)

    def _send_confirmation(self, email: str, proof: str) -> None:
        path = reverse("accounts:confirm_registration", kwargs={"proof": proof}) # generate the URL path for the confirmation link
        send_registration_confirmation(email, self.request.build_absolute_uri(path))


@never_cache
@require_http_methods(["GET", "POST"])
def confirm_registration(request, proof: str):
    template = "accounts/registration_confirm.html"
    try:
        if request.method == "GET": # to get on confirmation page, check if the proof is valid and can be confirmed
            if registration.can_confirm(proof):
                return render(request, template, {"can_confirm": True})
        elif registration.confirm(proof): # to post on confirmation page, attempt to confirm the registration with the provided proof
            messages.success(request, "Email подтверждён. Теперь можно войти в Everreads.")
            return redirect("accounts:login")
    except RegistrationConflict:
        return render(request, template, status=409)
    except DatabaseError:
        return render(request, template, {"unavailable": True}, status=503)
    return render(request, template, status=404)
