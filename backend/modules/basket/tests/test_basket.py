from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.db import OperationalError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils.html import escape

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
        self.assertContains(page, '<span class="basket-count" aria-hidden="true">2</span>', html=True)
        self.assertContains(page, "Александр Пушкин")
        self.assertNotContains(page, 'src="https://covers.example.test/onegin.jpg"')
        self.assertContains(page, "Без обложки", count=2)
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
        self.assertNotContains(response, "Книга в корзине.")
        self.assertContains(response, 'class="secondary basket-state"')
        self.assertContains(response, '<span class="basket-count" aria-hidden="true">1</span>', html=True)

    def test_login_redirect_and_get_cannot_create_a_basket_item_by_themselves(self):
        target = reverse("basket:index", query={"add": self.edition.pk})
        response = self.client.post(self.login, {
            "username": self.reader.username, "password": self.password, "next": target,
        })
        self.assertRedirects(response, target)
        self.assertEqual(self.client.get(self.add).status_code, 405)
        self.assertFalse(BasketItem.objects.exists())

    def test_catalog_buy_adds_selected_edition_and_preserves_search_and_filters(self):
        self.client.force_login(self.reader)
        target = reverse("catalog:index", query={"q": "Онегин", "isbn": self.edition.isbn, "sort": "yearDesc"})
        catalog_query = urlsplit(target).query
        catalog = self.client.get(target)
        self.assertContains(catalog, f'action="{self.add}"')
        self.assertContains(catalog, '<span class="basket-count" aria-hidden="true">0</span>', html=True)
        self.assertContains(catalog, f'name="catalog_query" value="{escape(catalog_query)}"')

        response = self.client.post(self.add, {"catalog_query": catalog_query}, follow=True)
        self.assertRedirects(response, target)
        self.assertNotContains(response, "Книга в корзине.")
        self.assertContains(response, 'class="buy basket-state"')
        self.assertContains(response, '<span class="basket-count" aria-hidden="true">1</span>', html=True)
        self.assertNotContains(response, f'action="{self.add}"')
        self.assertEqual(list(BasketItem.objects.values_list("edition_id", flat=True)), [self.edition.pk])

    def test_guest_catalog_purchase_returns_to_results_after_login(self):
        catalog_query = "isbn=" + self.edition.isbn
        to_login = self.client.post(self.add, {"catalog_query": catalog_query}, HTTP_ACCEPT="application/json")
        self.assertEqual(to_login.status_code, 401)
        login_url = urlsplit(to_login.json()["login_url"])
        self.assertEqual(login_url.path, self.login)
        next_url = parse_qs(login_url.query)["next"][0]
        response = self.client.post(self.login, {
            "username": self.reader.username, "password": self.password, "next": next_url,
        })
        self.assertRedirects(response, reverse("catalog:index", query={"isbn": self.edition.isbn}))
        self.assertTrue(BasketItem.objects.filter(account=self.reader, edition=self.edition).exists())

    def test_ajax_add_returns_current_accounts_count_without_redirect(self):
        BasketItem.objects.create(account=self.other_reader, edition=self.edition)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.reader)
        client.get(self.detail)
        self.assertEqual(client.post(self.add, HTTP_ACCEPT="application/json").status_code, 403)
        csrf = {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
        for url, count in ((self.add, 1), (self.add, 1), (reverse("basket:add", args=[self.other_edition.pk]), 2)):
            with self.subTest(url=url, count=count):
                response = client.post(url, csrf, HTTP_ACCEPT="application/json")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"basket_count": count})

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
        empty_basket = self.client.get(self.index)
        self.assertContains(empty_basket, "Корзина пуста.")
        self.assertContains(empty_basket, '<span class="basket-count" aria-hidden="true">0</span>', html=True)
        self.assertContains(self.client.get(self.detail), "Добавить в корзину")

    def test_missing_edition_returns_404(self):
        self.client.force_login(self.reader)
        url = reverse("basket:add", args=[99999])
        self.assertEqual(self.client.post(url).status_code, 404)
        response = self.client.post(url, HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": "Издание не найдено."})
        self.assertFalse(BasketItem.objects.exists())

    def test_read_and_write_errors_offer_retry(self):
        self.client.force_login(self.reader)
        with patch.object(DjangoBasketRepository, "list_edition_ids", side_effect=OperationalError):
            page = self.client.get(self.index)
        self.assertContains(page, "Повторить загрузку", status_code=503)
        self.assertNotContains(page, "Корзина пуста.", status_code=503)

        with patch.object(DjangoBasketRepository, "add", side_effect=OperationalError):
            page = self.client.post(self.add, follow=True)
            response = self.client.post(self.add, HTTP_ACCEPT="application/json")
        self.assertContains(page, "Не удалось подтвердить добавление в корзину.")
        self.assertEqual(response.status_code, 503)
        self.assertIn("Не удалось подтвердить добавление в корзину.", response.json()["error"])
        self.assertFalse(BasketItem.objects.exists())

        BasketItem.objects.create(account=self.reader, edition=self.edition)
        with patch.object(DjangoBasketRepository, "remove", side_effect=OperationalError):
            page = self.client.post(self.remove)
        self.assertContains(page, "Повторить удаление", status_code=503)
        self.assertTrue(BasketItem.objects.filter(account=self.reader, edition=self.edition).exists())
