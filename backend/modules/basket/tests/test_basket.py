from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.db import OperationalError
from django.test import Client, TestCase
from django.urls import reverse

from modules.catalog.models import Author, Edition

from ..infrastructure.db.basket_impl import DjangoBasketRepository
from ..models import BasketItem


class BasketTests(TestCase):
    password = "Basket-test-password-2026!"

    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.reader = users.create_user("basket-reader", "basket-reader@example.test", cls.password)
        cls.other_reader = users.create_user("other-reader", "other-reader@example.test", cls.password)
        cls.edition = Edition.objects.create(
            title="Евгений Онегин", isbn="9780520346581", cover_path="https://covers.example.test/onegin.jpg"
        )
        cls.other_edition = Edition.objects.create(title="Евгений Онегин", isbn="9785171000064")
        cls.edition.authors.add(Author.objects.create(name="Александр Пушкин"))

    def setUp(self):
        self.index = reverse("basket:index")
        self.add = reverse("basket:add", args=[self.edition.pk])
        self.remove = reverse("basket:remove", args=[self.edition.pk])
        self.detail = reverse("catalog:detail", args=[self.edition.pk])
        self.login = reverse("accounts:login")

    def test_add_is_idempotent_and_distinct_editions_survive_new_session(self):
        self.client.force_login(self.reader)
        self.assertContains(self.client.get(self.detail), f'action="{self.add}"')
        self.assertRedirects(self.client.post(self.add), self.detail)
        self.assertContains(self.client.get(self.detail), "В корзине")
        self.assertRedirects(self.client.post(self.add), self.detail)
        self.assertEqual(BasketItem.objects.count(), 1)
        other_add = reverse("basket:add", args=[self.other_edition.pk])
        self.client.post(other_add)

        new_session = Client()
        new_session.force_login(self.reader)
        page = new_session.get(self.index)
        self.assertContains(page, "Александр Пушкин")
        self.assertContains(page, 'src="https://covers.example.test/onegin.jpg"')
        self.assertContains(page, f'href="{self.detail}"')
        self.assertEqual([edition.edition_id for edition, _ in page.context["items"]], [self.other_edition.pk, self.edition.pk])

    def test_guest_add_resumes_only_after_successful_csrf_protected_login(self):
        client = Client(enforce_csrf_checks=True)
        client.get(self.detail)
        token = client.cookies["csrftoken"].value
        self.assertEqual(client.post(self.add).status_code, 403)
        to_login = client.post(self.add, {"csrfmiddlewaretoken": token})
        self.assertEqual(urlsplit(to_login.url).path, self.login)
        target = parse_qs(urlsplit(to_login.url).query)["next"][0]
        self.assertFalse(BasketItem.objects.exists())
        self.assertContains(client.get(to_login.url), f'name="next" value="{target}"')
        login = {"username": self.reader.username, "next": target, "csrfmiddlewaretoken": token}
        self.assertEqual(client.post(self.login, {**login, "password": "wrong"}).status_code, 200)
        self.assertFalse(BasketItem.objects.exists())

        response = client.post(self.login, {**login, "password": self.password}, follow=True)
        self.assertRedirects(response, self.detail)
        self.assertTrue(BasketItem.objects.filter(account=self.reader, edition=self.edition).exists())
        self.assertContains(response, "Книга в корзине.")

    def test_login_redirect_and_get_cannot_create_a_basket_item_by_themselves(self):
        target = reverse("basket:index", query={"add": self.edition.pk})
        response = self.client.post(self.login, {
            "username": self.reader.username, "password": self.password, "next": target,
        })
        self.assertRedirects(response, target)
        self.assertEqual(self.client.get(self.add).status_code, 405)
        self.assertFalse(BasketItem.objects.exists())

    def test_only_owner_sees_and_removes_their_items(self):
        BasketItem.objects.create(account=self.reader, edition=self.edition)
        self.assertRedirects(self.client.get(self.index), f"{self.login}?next={self.index}")
        self.assertRedirects(self.client.post(self.remove), f"{self.login}?next={self.index}")
        self.client.force_login(self.other_reader)
        self.assertContains(self.client.get(self.index), "Корзина пуста.")
        self.assertRedirects(self.client.post(self.remove), self.index)
        self.assertTrue(BasketItem.objects.filter(account=self.reader, edition=self.edition).exists())

        other_item = BasketItem.objects.create(account=self.other_reader, edition=self.edition)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(self.remove).status_code, 405)
        self.assertRedirects(self.client.post(self.remove), self.index)
        self.assertRedirects(self.client.post(self.remove), self.index)
        self.assertEqual(list(BasketItem.objects.values_list("pk", flat=True)), [other_item.pk])
        self.assertContains(self.client.get(self.index), "Корзина пуста.")
        self.assertContains(self.client.get(self.detail), "Добавить в корзину")

    def test_missing_edition_returns_404(self):
        self.client.force_login(self.reader)
        self.assertEqual(self.client.post(reverse("basket:add", args=[99999])).status_code, 404)
        self.assertFalse(BasketItem.objects.exists())

    def test_read_and_write_errors_offer_retry(self):
        self.client.force_login(self.reader)
        with patch.object(DjangoBasketRepository, "list_edition_ids", side_effect=OperationalError):
            page = self.client.get(self.index)
        self.assertContains(page, "Повторить загрузку", status_code=503)
        self.assertNotContains(page, "Корзина пуста.", status_code=503)

        with patch.object(DjangoBasketRepository, "add", side_effect=OperationalError):
            page = self.client.post(self.add, follow=True)
        self.assertContains(page, "Не удалось подтвердить добавление в корзину.")
        self.assertFalse(BasketItem.objects.exists())

        BasketItem.objects.create(account=self.reader, edition=self.edition)
        with patch.object(DjangoBasketRepository, "remove", side_effect=OperationalError):
            page = self.client.post(self.remove)
        self.assertContains(page, "Повторить удаление", status_code=503)
        self.assertTrue(BasketItem.objects.filter(account=self.reader, edition=self.edition).exists())
