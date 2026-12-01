from datetime import datetime, timedelta
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import SESSION_KEY
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.db import OperationalError
from django.test import Client, TestCase
from django.urls import reverse

from ..models import Account


class PasswordResetTests(TestCase):
    old_password = "Original!Password-2026"
    new_password = "Another!Password-2026"

    @classmethod
    def setUpTestData(cls):
        cls.account = Account.objects.create_user("reader", "reader@example.test", cls.old_password)

    def request_link(self):
        response = self.client.post(reverse("accounts:password_reset"), {"email": self.account.email.upper()})
        self.assertRedirects(response, reverse("accounts:password_reset_sent"))
        email = mail.outbox[-1]
        self.assertEqual(email.to, [self.account.email])
        link = next(line for line in email.body.splitlines() if line.startswith("http://"))
        return urlsplit(link).path

    def test_reset_from_login_changes_password_and_invalidates_links_and_sessions(self):
        login = reverse("accounts:login")
        self.assertContains(self.client.get(login), reverse("accounts:password_reset"))

        other_devices = (Client(), Client())
        for device in other_devices:
            device.force_login(self.account)
        settings = reverse("accounts:settings")
        for device in other_devices:
            self.assertEqual(device.get(settings).status_code, 200)

        link = self.request_link()
        confirmation = self.client.get(link, follow=True)
        form_url, status = confirmation.redirect_chain[-1]
        self.assertEqual(status, 302)
        self.assertTrue(form_url.endswith("/set-password/"))
        self.assertContains(confirmation, "Сохранить пароль")

        response = self.client.post(
            form_url, {"new_password1": self.new_password, "new_password2": self.new_password}, follow=True
        )
        self.assertRedirects(response, login)
        self.assertContains(response, "Пароль изменён")
        self.assertNotIn(SESSION_KEY, self.client.session)

        for device in other_devices:
            self.assertRedirects(device.get(settings), f"{login}?next={settings}")
        self.assertContains(self.client.get(link), "Ссылка недействительна")
        self.client.post(login, {"username": self.account.username, "password": self.old_password})
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.client.post(login, {"username": self.account.username, "password": self.new_password})
        self.assertEqual(self.client.session[SESSION_KEY], str(self.account.pk))

    def test_invalid_new_password_preserves_the_link(self):
        form_url = self.client.get(self.request_link())["Location"]
        response = self.client.post(form_url, {"new_password1": "123", "new_password2": "123"})

        self.assertTrue(response.context["form"].errors["new_password2"])
        self.assertContains(self.client.get(form_url), "Сохранить пароль")
        self.account.refresh_from_db()
        self.assertTrue(self.account.check_password(self.old_password))

    def test_unknown_email_receives_the_same_confirmation_without_a_message(self):
        self.request_link()
        response = self.client.post(reverse("accounts:password_reset"), {"email": "unknown@example.test"})

        self.assertRedirects(response, reverse("accounts:password_reset_sent"))
        self.assertEqual(len(mail.outbox), 1)

    def test_link_expires_after_24_hours_even_if_the_form_was_already_opened(self):
        issued_at = datetime(2026, 12, 1, 10)
        with patch.object(default_token_generator, "_now", return_value=issued_at):
            link = self.request_link()

        with patch.object(default_token_generator, "_now", return_value=issued_at + timedelta(hours=23, minutes=59)):
            confirmation = self.client.get(link, follow=True)
            form_url = confirmation.redirect_chain[-1][0]
            self.assertContains(confirmation, "Сохранить пароль")

        with patch.object(default_token_generator, "_now", return_value=issued_at + timedelta(hours=24, seconds=1)):
            response = self.client.post(
                form_url, {"new_password1": self.new_password, "new_password2": self.new_password}
            )
            self.assertContains(response, "Ссылка недействительна")
        self.account.refresh_from_db()
        self.assertTrue(self.account.check_password(self.old_password))

    def test_delivery_failure_allows_retry(self):
        with patch("modules.accounts.infrastructure.mail.send_mail", side_effect=OSError):
            response = self.client.post(reverse("accounts:password_reset"), {"email": self.account.email})

        self.assertContains(response, "Не удалось отправить ссылку", status_code=503)
        self.request_link()

    def test_save_failure_allows_retry_with_the_same_link(self):
        form_url = self.client.get(self.request_link())["Location"]
        data = {"new_password1": self.new_password, "new_password2": self.new_password}
        with patch(
            "modules.accounts.infrastructure.db.password_reset_impl.DjangoPasswordResetCandidate.change_password",
            side_effect=OperationalError,
        ):
            response = self.client.post(form_url, data)

        self.assertContains(response, "Не удалось сохранить новый пароль", status_code=503)
        self.assertRedirects(self.client.post(form_url, data), reverse("accounts:login"))
