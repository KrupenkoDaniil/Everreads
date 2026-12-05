from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape

from ..infrastructure.db.catalog_impl import DjangoAuthorRepository, DjangoEditionRepository
from ..models import Edition


class CatalogReadFailureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.edition = Edition.objects.create(title="Ведьмак", isbn="9785171000019", publication_year=2025)
        Edition.objects.create(title="Ведьмак", isbn="9785171000026", publication_year=2022)
        Edition.objects.create(title="Другая книга", isbn="9785171000033", publication_year=2025)

    def test_catalog_and_search_retry_after_read_failure(self):
        catalog_url = reverse("catalog:index")
        search_url = reverse("catalog:index", query={"q": "Ведьмак", "from": 2025, "sort": "yearDesc"})
        cases = (
            (catalog_url, DjangoAuthorRepository, "list_authors", 3),
            (search_url, DjangoEditionRepository, "list_editions", 1),
        )
        for url, repository, method, expected_count in cases:
            with self.subTest(url=url):
                with patch.object(repository, method, side_effect=OperationalError("Read failed")):
                    unavailable = self.client.get(url)
                    fragment = self.client.get(url, HTTP_ACCEPT="text/vnd.everreads.catalog-results+html")

                self.assertContains(unavailable, "Не удалось загрузить каталог.", status_code=503)
                self.assertContains(unavailable, f'href="{escape(url)}">Повторить запрос</a>', status_code=503)
                self.assertNotContains(unavailable, 'class="catalog-empty"', status_code=503)
                self.assertEqual(fragment.status_code, 503)

                retried = self.client.get(url)

                self.assertEqual(retried.status_code, 200)
                editions = retried.context["editions"]
                self.assertEqual(len(editions), expected_count)
                self.assertIn(self.edition.pk, [edition.edition_id for edition in editions])

    def test_edition_card_retries_after_read_failure(self):
        url = reverse("catalog:detail", args=[self.edition.pk])
        with patch.object(DjangoEditionRepository, "get_edition", side_effect=OperationalError("Read failed")):
            unavailable = self.client.get(url)

        self.assertContains(unavailable, "Не удалось загрузить карточку издания.", status_code=503)
        self.assertContains(unavailable, f'href="{url}">Повторить запрос</a>', status_code=503)

        retried = self.client.get(url)

        self.assertContains(retried, f"<dd>{self.edition.isbn}</dd>", html=True)
