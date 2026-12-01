from django.core.mail import send_mail

from ..core.services.commands import PasswordResetEmailUnavailable, RegistrationEmailUnavailable


def send_registration_confirmation(email: str, confirmation_url: str) -> None:
    _send_account_email(
        email,
        "Подтвердите email в Everreads",
        f"Откройте ссылку и подтвердите email, чтобы завершить регистрацию.\n\n{confirmation_url}\n",
        RegistrationEmailUnavailable,
    )


def send_password_reset(email: str, reset_url: str) -> None:
    _send_account_email(
        email,
        "Восстановление пароля Everreads",
        "Перейдите по ссылке, чтобы задать новый пароль. Ссылка действует 24 часа.\n\n"
        f"{reset_url}\n\nЕсли вы не запрашивали восстановление, просто оставьте письмо без ответа.\n",
        PasswordResetEmailUnavailable,
    )


def _send_account_email(email: str, subject: str, body: str, unavailable: type[Exception]) -> None:
    try:
        sent = send_mail(subject, body, None, [email])
    except OSError as error:
        raise unavailable from error
    if sent != 1:
        raise unavailable
