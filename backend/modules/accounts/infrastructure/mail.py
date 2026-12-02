import logging

from django.core.mail import send_mail


logger = logging.getLogger(__name__)


def send_registration_confirmation(email: str, confirmation_url: str) -> None:
    _send_account_email(
        email,
        "Подтвердите email в Everreads",
        "Откройте ссылку и подтвердите email, чтобы завершить регистрацию. Ссылка действует 24 часа.\n\n"
        f"{confirmation_url}\n\nЕсли вы не регистрировались в Everreads, просто оставьте письмо без ответа.\n",
    )


def send_password_reset(email: str, reset_url: str) -> None:
    _send_account_email(
        email,
        "Восстановление пароля Everreads",
        "Перейдите по ссылке, чтобы задать новый пароль. Ссылка действует 24 часа.\n\n"
        f"{reset_url}\n\nЕсли вы не запрашивали восстановление, просто оставьте письмо без ответа.\n",
    )


def _send_account_email(email: str, subject: str, body: str) -> None:
    try:
        sent = send_mail(subject, body, None, [email])
    except OSError as error:
        logger.warning("Account email delivery failed (%s).", type(error).__name__)
        raise
    if sent != 1:
        logger.warning("The email backend did not accept the account email.")
        raise OSError("Account email was not sent.")
