from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.db import OperationalError
from django.test import Client, TestCase
from django.urls import reverse

from modules.basket.models import BasketItem
from modules.catalog.models import Edition

from ..infrastructure.db.library_impl import DjangoLibraryRepository
from ..models import LibraryEntry


class LibraryTests(TestCase):
    password = "Library-test-password-2026!"

    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.reader = users.create_user("library-reader", "library-reader@example.test", cls.password)
        cls.other_reader = users.create_user("other-reader", "library-other@example.test", cls.password)
        cls.edition = Edition.objects.create(title="Евгений Онегин", isbn="9780520346581")

    def setUp(self):
        self.index = reverse("library:index")
        self.add = reverse("library:add", args=[self.edition.pk])
        self.detail = reverse("catalog:detail", args=[self.edition.pk])
        self.login = reverse("accounts:login")

    def test_adding_from_detail_persists_one_personal_entry_and_uses_catalog_title(self):
        self.client.force_login(self.reader)
        self.assertContains(self.client.get(self.detail), f'action="{self.add}"')
        self.assertRedirects(self.client.post(self.add), self.detail)
        self.assertRedirects(self.client.post(self.add), self.detail)
        self.assertEqual(LibraryEntry.objects.filter(account=self.reader, edition=self.edition).count(), 1)
        self.assertContains(self.client.get(self.detail), "В библиотеке")
        self.assertFalse(BasketItem.objects.exists())

        Edition.objects.filter(pk=self.edition.pk).update(title="Онегин, новое название")
        new_session = Client()
        new_session.force_login(self.reader)
        page = new_session.get(self.index)
        self.assertContains(page, "Хочу почитать")
        self.assertContains(page, f'<a class="link" href="{self.detail}">Онегин, новое название</a>', html=True)
        self.assertNotContains(page, "Сортировка")

        new_session.force_login(self.other_reader)
        self.assertNotContains(new_session.get(self.index), "Онегин, новое название")
        self.assertNotContains(new_session.get(self.detail), "В библиотеке")

    def test_guest_add_from_catalog_resumes_after_login_and_keeps_search(self):
        client = Client(enforce_csrf_checks=True)
        target = reverse("catalog:index", query={"isbn": self.edition.isbn})
        self.assertContains(client.get(target), f'action="{self.add}"')
        self.assertEqual(client.post(self.add).status_code, 403)
        token = client.cookies["csrftoken"].value
        to_login = client.post(self.add, {"catalog_query": urlsplit(target).query, "csrfmiddlewaretoken": token})
        self.assertEqual(urlsplit(to_login.url).path, self.login)
        self.assertFalse(LibraryEntry.objects.exists())
        next_url = parse_qs(urlsplit(to_login.url).query)["next"][0]

        response = client.post(self.login, {
            "username": self.reader.username, "password": self.password, "next": next_url,
            "csrfmiddlewaretoken": token,
        }, follow=True)
        self.assertRedirects(response, target)
        self.assertContains(response, "В библиотеке")
        self.assertTrue(LibraryEntry.objects.filter(account=self.reader, edition=self.edition).exists())

    def test_json_add_requires_csrf_and_returns_success_without_duplicates(self):
        client = Client(enforce_csrf_checks=True, HTTP_ACCEPT="application/json")
        client.force_login(self.reader)
        client.get(self.detail)
        self.assertEqual(client.post(self.add).status_code, 403)
        csrf = {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}

        with patch.object(DjangoLibraryRepository, "add", side_effect=OperationalError):
            failure = client.post(self.add, csrf)
        self.assertEqual(failure.status_code, 503)
        self.assertIn("error", failure.json())

        for _ in range(2):
            response = client.post(self.add, csrf)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"added": True})
        self.assertEqual(LibraryEntry.objects.filter(account=self.reader, edition=self.edition).count(), 1)
        self.assertFalse(BasketItem.objects.exists())

    def test_json_guest_add_returns_login_url_and_resumes_the_same_action(self):
        response = self.client.post(self.add, {"catalog_query": "q=Онегин"}, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 401)
        self.assertFalse(LibraryEntry.objects.exists())
        login_url = urlsplit(response.json()["login_url"])
        self.assertEqual(login_url.path, self.login)
        response = self.client.post(self.login, {
            "username": self.reader.username, "password": self.password,
            "next": parse_qs(login_url.query)["next"][0],
        })
        self.assertRedirects(response, reverse("catalog:index", query={"q": "Онегин"}))
        self.assertTrue(LibraryEntry.objects.filter(account=self.reader, edition=self.edition).exists())

    def test_private_library_and_login_redirect_cannot_add_without_post(self):
        self.assertRedirects(self.client.get(self.index), f"{self.login}?next={self.index}")
        target = reverse("library:index", query={"add": self.edition.pk})
        response = self.client.post(self.login, {
            "username": self.reader.username, "password": self.password, "next": target,
        })
        self.assertRedirects(response, target)
        self.assertEqual(self.client.get(self.add).status_code, 405)
        self.assertEqual(self.client.post(reverse("library:add", args=[99999])).status_code, 404)
        self.assertFalse(LibraryEntry.objects.exists())

    def test_remove_only_affects_the_selected_entry_of_its_owner(self):
        entry = LibraryEntry.objects.create(account=self.reader, edition=self.edition)
        other_entry = LibraryEntry.objects.create(account=self.other_reader, edition=self.edition)
        basket_item = BasketItem.objects.create(account=self.reader, edition=self.edition)
        remove = reverse("library:remove", args=[entry.pk])

        self.assertRedirects(self.client.post(remove), f"{self.login}?next={self.index}")
        self.client.force_login(self.other_reader)
        self.assertRedirects(self.client.post(remove), self.index)
        self.assertTrue(LibraryEntry.objects.filter(pk=entry.pk).exists())

        owner = Client(enforce_csrf_checks=True)
        owner.force_login(self.reader)
        page = owner.get(self.index)
        self.assertContains(page, f'action="{remove}"')
        self.assertNotContains(page, "data-confirm")
        self.assertEqual(owner.get(remove).status_code, 405)
        self.assertEqual(owner.post(remove).status_code, 403)
        csrf = {"csrfmiddlewaretoken": owner.cookies["csrftoken"].value}
        response = owner.post(remove, csrf, follow=True)
        self.assertRedirects(response, self.index)
        self.assertNotContains(response, self.edition.title)
        self.assertContains(owner.get(self.detail), "Добавить в библиотеку")
        self.assertTrue(LibraryEntry.objects.filter(pk=other_entry.pk).exists())
        self.assertTrue(BasketItem.objects.filter(pk=basket_item.pk).exists())
        self.assertTrue(Edition.objects.filter(pk=self.edition.pk).exists())

        owner.post(self.add, csrf)
        self.assertRedirects(owner.post(remove, csrf), self.index)
        self.assertTrue(LibraryEntry.objects.filter(account=self.reader, edition=self.edition).exists())

    def test_database_failures_allow_retry(self):
        self.client.force_login(self.reader)
        with patch.object(DjangoLibraryRepository, "list_entries", side_effect=OperationalError):
            response = self.client.get(self.index)
        self.assertContains(response, "Повторить загрузку", status_code=503)

        with patch.object(DjangoLibraryRepository, "add", side_effect=OperationalError):
            response = self.client.post(self.add, follow=True)
        self.assertContains(response, "Не удалось добавить книгу в библиотеку.")
        self.assertFalse(LibraryEntry.objects.exists())

        entry = LibraryEntry.objects.create(account=self.reader, edition=self.edition)
        remove = reverse("library:remove", args=[entry.pk])
        with patch.object(DjangoLibraryRepository, "remove", side_effect=OperationalError):
            response = self.client.post(remove, follow=True)
        self.assertContains(response, "Не удалось убрать книгу из библиотеки.")
        self.assertContains(response, f'action="{remove}"')
        self.assertTrue(LibraryEntry.objects.filter(pk=entry.pk).exists())
