from smtplib import SMTPRecipientsRefused
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import SESSION_KEY
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from ..models import Account, RegistrationRequest


class RegistrationTests(TestCase):
    data = {"username": "reader", "email": "reader@example.test", "password": "Forest&Chapters-4721"}

    def test_letter_has_https_url_and_account_requires_confirmation(self):
        response = self.client.post(reverse("accounts:register"), self.data, secure=True)
        self.assertRedirects(response, reverse("accounts:registration_sent"))
        self.assertFalse(Account.objects.exists())
        self.assertTrue(RegistrationRequest.objects.exists())
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, [self.data["email"]])
        link = next(line for line in email.body.splitlines() if line.startswith("https://"))
        self.assertEqual(urlsplit(link).netloc, "testserver")
        confirmation = urlsplit(link).path

        self.assertContains(self.client.get(confirmation), "Подтвердить email")
        self.assertFalse(Account.objects.exists())
        self.assertRedirects(self.client.post(confirmation), reverse("accounts:login"))
        self.assertFalse(RegistrationRequest.objects.exists())
        self.assertEqual(self.client.get(confirmation).status_code, 404)
        self.client.post(reverse("accounts:login"), {"username": self.data["email"], "password": self.data["password"]})
        self.assertIn(SESSION_KEY, self.client.session)

    def test_smtp_rejection_releases_the_registration_for_retry(self):
        url = reverse("accounts:register")
        with patch(
            "modules.accounts.infrastructure.mail.send_mail",
            side_effect=SMTPRecipientsRefused({self.data["email"]: (550, b"recipient rejected")}),
        ), self.assertLogs("modules.accounts.infrastructure.mail", level="WARNING"):
            response = self.client.post(url, self.data)

        self.assertContains(response, "Не удалось отправить письмо", status_code=503)
        self.assertFalse(RegistrationRequest.objects.exists())
        self.assertRedirects(self.client.post(url, self.data), reverse("accounts:registration_sent"))

    @override_settings(ACCOUNT_EMAIL_ENABLED=False)
    def test_disabled_email_does_not_claim_registration_was_sent(self):
        response = self.client.post(reverse("accounts:register"), self.data)
        self.assertContains(response, "Не удалось отправить письмо", status_code=503)
        self.assertFalse(RegistrationRequest.objects.exists())
        self.assertEqual(len(mail.outbox), 0)
