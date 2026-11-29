from django.core.mail import send_mail

from ..core.services.commands import RegistrationEmailUnavailable


def send_registration_confirmation(email: str, confirmation_url: str) -> None:
    try:
        sent = send_mail(
            "Подтвердите email в Everreads",
            f"Откройте ссылку и подтвердите email, чтобы завершить регистрацию.\n\n{confirmation_url}\n",
            None,
            [email],
        )
    except OSError as error:
        raise RegistrationEmailUnavailable from error
    if sent != 1:
        raise RegistrationEmailUnavailable
