from django.test import TestCase
from django.urls import reverse

from ..core.domain.edition import Edition
from ..models import Author as AuthorModel
from ..models import Edition as EditionModel


class CatalogViewTests(TestCase):
    def test_guest_can_open_catalog(self):
        title = "Ведьмак. Последнее желание"
        first = EditionModel.objects.create(title=title, isbn="9785171000019", publication_year=2022)
        second = EditionModel.objects.create(title=title, isbn="9785171000064", publication_year=2025)
        author = AuthorModel.objects.create(name="Анджей Сапковский")
        first.authors.add(author)

        response = self.client.get(reverse("catalog:index"))

        self.assertTemplateUsed(response, "catalog/index.html")
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, f"{title} (2022)")
        self.assertContains(response, f"{title} (2025)")

        editions = response.context["editions"]
        self.assertIsInstance(editions[0], Edition)
        self.assertIsInstance(editions[1], Edition)
        self.assertEqual([edition.edition_id for edition in editions], [first.pk, second.pk])
        self.assertEqual(editions[0].author_ids, (author.pk,))
        self.assertEqual(editions[1].author_ids, ())

        for item in (first, second):
            with self.subTest(edition_id=item.pk):
                url = reverse("catalog:detail", kwargs={"edition_id": item.pk})
                self.assertContains(response, f'href="{url}"')

                detail = self.client.get(url)
                self.assertTemplateUsed(detail, "catalog/detail.html")
                self.assertContains(detail, item.isbn)
                self.assertContains(detail, f"<dd>{item.publication_year}</dd>")
                self.assertEqual(detail.context["edition"].edition_id, item.pk)

    def test_guest_can_search_catalog(self):
        title = "Ведьмак. Последнее желание"
        first = EditionModel.objects.create(title=title, isbn="9785171000019")
        second = EditionModel.objects.create(title=title, isbn="9785171000064")
        first.authors.add(AuthorModel.objects.create(name="Анджей Сапковский"))
        url = reverse("catalog:index")

        cases = (
            ("САПКОВСКИЙ ведьмак", [first.pk]),
            ("ведьмак 9785171000064", [second.pk]),
            ("ведьмак отсутствующий", []),
            ("   ", [first.pk, second.pk]),
        )
        for query, expected in cases:
            with self.subTest(query=query):
                response = self.client.get(url, {"q": query})

                self.assertContains(response, f'value="{query.strip()}"')
                self.assertEqual([edition.edition_id for edition in response.context["editions"]], expected)
                if not expected:
                    self.assertContains(response, "По запросу ничего не найдено.")

    def test_missing_edition_returns_404(self):
        url = reverse("catalog:detail", kwargs={"edition_id": 99999})

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)
