from unittest.mock import patch

from django.contrib.auth import SESSION_KEY, aauthenticate
from django.contrib.auth.models import Permission
from django.db import IntegrityError, OperationalError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from modules.catalog.models import Edition

from ..models import Account


class AccountLoginTests(TestCase):
    password = "A-test-password-2026!"

    @classmethod
    def setUpTestData(cls):
        cls.account = Account.objects.create_user("reader", "reader@example.test", cls.password)
        cls.edition = Edition.objects.create(title="Книга для проверки входа", isbn="9785171000064")

    def test_login_by_username_or_email_returns_to_the_edition(self):
        target = reverse("catalog:detail", args=[self.edition.pk])
        for identifier in ("reader", "READER@EXAMPLE.TEST"):
            with self.subTest(identifier=identifier):
                client = Client()
                response = client.post(
                    reverse("accounts:login"), {"username": identifier, "password": self.password, "next": target}
                )
                self.assertRedirects(response, target)
                self.assertEqual(client.session[SESSION_KEY], str(self.account.pk))
                page = client.get(target)
                self.assertEqual(page.wsgi_request.user, self.account)
                self.assertContains(page, "Выйти")
        self.assertNotEqual(self.account.password, self.password)
        self.assertTrue(self.account.check_password(self.password))

    async def test_async_authentication_accepts_email(self):
        account = await aauthenticate(username="READER@EXAMPLE.TEST", password=self.password)
        self.assertEqual(account, self.account)

    def test_existing_session_can_use_the_original_backend_path(self):
        previous_backend = "modules.accounts.infrastructure.authentication.AccountBackend"
        self.client.force_login(self.account, backend=previous_backend)
        page = self.client.get(reverse("catalog:index"))
        self.assertEqual(page.wsgi_request.user, self.account)

    def test_wrong_password_and_disabled_account_do_not_create_a_session(self):
        url = reverse("accounts:login")
        response = self.client.post(url, {"username": "reader", "password": "wrong"})
        self.assertContains(response, "Проверьте логин или email и пароль")
        self.assertNotIn(SESSION_KEY, self.client.session)

        Account.objects.filter(pk=self.account.pk).update(is_active=False)
        response = self.client.post(url, {"username": "reader", "password": self.password})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_post_requires_csrf_and_logout_ends_the_session(self):
        client = Client(enforce_csrf_checks=True)
        login = reverse("accounts:login")
        logout = reverse("accounts:logout")
        credentials = {"username": "reader", "password": self.password}
        self.assertEqual(client.post(login, credentials).status_code, 403)
        client.get(login)
        token = client.cookies["csrftoken"].value
        self.assertRedirects(client.post(login, {**credentials, "csrfmiddlewaretoken": token}), reverse("catalog:index"))
        self.assertEqual(client.get(logout).status_code, 405)
        self.assertEqual(client.post(logout).status_code, 403)
        token = client.cookies["csrftoken"].value
        self.assertRedirects(client.post(logout, {"csrfmiddlewaretoken": token}), reverse("catalog:index"))
        self.assertFalse(client.get(reverse("catalog:index")).wsgi_request.user.is_authenticated)

    def test_external_next_falls_back_to_the_catalog(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "reader", "password": self.password, "next": "https://example.invalid/"},
        )
        self.assertRedirects(response, reverse("catalog:index"))

    def test_email_identifies_one_account_and_can_be_longer_than_username(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Account.objects.create_user("other", "READER@EXAMPLE.TEST", self.password)

        email = "reader@" + "a" * 60 + "." + "b" * 60 + "." + "c" * 45 + ".test"
        account = Account.objects.create_user("long-email", email, self.password)
        response = self.client.post(reverse("accounts:login"), {"username": email, "password": self.password})
        self.assertRedirects(response, reverse("catalog:index"))
        self.assertEqual(self.client.session[SESSION_KEY], str(account.pk))

    def test_admin_entry_and_model_permission_are_separate(self):
        self.client.force_login(self.account)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)

        staff = Account.objects.create_user("staff", "staff@example.test", self.password, is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)
        path = reverse("admin:accounts_account_changelist")
        self.assertEqual(self.client.get(path).status_code, 403)
        staff.user_permissions.add(Permission.objects.get(content_type__app_label="accounts", codename="view_account"))
        self.assertEqual(self.client.get(path).status_code, 200)

    def test_login_storage_failure_allows_a_retry(self):
        path = reverse("accounts:login")
        with self.assertLogs("modules.accounts", level="ERROR"):
            with patch.object(Account.objects, "get", side_effect=OperationalError):
                response = self.client.post(path, {"username": "reader", "password": self.password})
        self.assertContains(response, "Не удалось войти. Попробуйте ещё раз.", status_code=503)
