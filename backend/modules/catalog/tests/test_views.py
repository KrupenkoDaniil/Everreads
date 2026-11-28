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
