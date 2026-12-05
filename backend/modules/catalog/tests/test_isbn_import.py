from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse

from config.wiring import isbn_request_view

from ..core.domain.isbn import normalize_isbn
from ..infrastructure.integrations.google_books import GoogleBooksLookup
from ..models import Author, Edition, Genre, IsbnRequest


ISBN = "9781441909503"
BULGAKOV_ISBN = "9785389263024"
GOOGLE_MATCH = [{"volumeInfo": {"industryIdentifiers": [{"identifier": ISBN}]}}]


class IsbnRequestTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.reader = users.create_user(username="reader", email="isbn-reader@example.test")
        cls.administrator = users.create_superuser(username="isbn-admin", email="isbn-admin@example.test")

    def setUp(self):
        self.form_url = reverse("catalog:isbn_request")

    def test_catalog_links_to_sign_in_for_guests(self):
        self.assertContains(self.client.get(reverse("catalog:index")), self.form_url)
        self.assertRedirects(self.client.get(self.form_url), f"{reverse('accounts:login')}?next={self.form_url}")
        self.assertEqual(self.client.post(self.form_url, {"isbn": ISBN}).status_code, 302)
        self.assertFalse(IsbnRequest.objects.exists())

    def test_invalid_isbn_leaves_form_open(self):
        self.client.force_login(self.reader)
        response = self.client.post(self.form_url, {"isbn": "9781441909500"})
        self.assertContains(response, "контрольной цифрой")
        self.assertFalse(IsbnRequest.objects.exists())

    def test_existing_legacy_isbn_opens_existing_edition(self):
        edition = Edition.objects.create(title="Существующее издание", isbn="1-4419-0950-8")
        self.client.force_login(self.reader)
        response = self.client.post(self.form_url, {"isbn": ISBN})
        self.assertRedirects(response, reverse("catalog:detail", args=[edition.pk]))
        self.assertFalse(IsbnRequest.objects.exists())

    def test_save_failure_keeps_request_for_retry(self):
        self.client.force_login(self.reader)
        service = isbn_request_view.view_initkwargs["service"]
        with (
            patch.object(service, "lookup", GoogleBooksLookup("")),
            patch("modules.catalog.models.IsbnRequestAttempt.objects.bulk_create", side_effect=OperationalError),
        ):
            response = self.client.post(self.form_url, {"isbn": ISBN})
        self.assertContains(response, "Попробуйте ещё раз", status_code=503)
        self.assertEqual(IsbnRequest.objects.get().status, IsbnRequest.Status.PENDING)

    def test_google_match_creates_request_and_returns_reader_to_catalog(self):
        self.client.force_login(self.reader)
        service = isbn_request_view.view_initkwargs["service"]
        with (
            patch.object(service, "lookup", GoogleBooksLookup("test-key")),
            patch("modules.catalog.infrastructure.integrations.google_books._get_volume_results",
                  return_value=GOOGLE_MATCH),
        ):
            response = self.client.post(self.form_url, {"isbn": ISBN})

        record = IsbnRequest.objects.get(status=IsbnRequest.Status.REVIEW)
        self.assertEqual(record.requester_id, self.reader.pk)
        self.assertRedirects(response, reverse("catalog:index"))
        self.assertEqual(record.attempts.get(source="Google Books").outcome, "preview")
        self.assertFalse(Edition.objects.exists())
        self.assertEqual(self.client.get(f"{self.form_url}{record.pk}/").status_code, 404)

    def test_administrator_can_create_edition_and_link_request(self):
        ticket = IsbnRequest.objects.create(isbn=ISBN, requester_id=self.reader.pk, status=IsbnRequest.Status.REVIEW)
        self.client.force_login(self.administrator)
        author_url = reverse("admin:catalog_author_add")
        genre_url = reverse("admin:catalog_genre_add")
        author_popup = self.client.post(author_url, {"name": "Александр Пушкин", "_to_field": "id", "_popup": "1"})
        genre_popup = self.client.post(genre_url, {"name": "Русская классика", "_to_field": "id", "_popup": "1"})
        self.assertTemplateUsed(author_popup, "admin/popup_response.html")
        self.assertTemplateUsed(genre_popup, "admin/popup_response.html")
        author = Author.objects.get(name="Александр Пушкин")
        genre = Genre.objects.get(name="Русская классика")

        add_url = reverse("admin:catalog_edition_add")
        detail = self.client.get(reverse("admin:catalog_isbnrequest_change", args=[ticket.pk]))
        self.assertContains(detail, f"{add_url}?isbn={ISBN}")
        self.assertContains(detail, "Посмотреть в Google Книгах")
        form = self.client.get(f"{add_url}?isbn={ISBN}")
        self.assertContains(form, f'href="{author_url}?_to_field=id&amp;_popup=1"')
        self.assertContains(form, f'href="{genre_url}?_to_field=id&amp;_popup=1"')
        self.assertContains(form, f'<option value="{author.pk}">{author.name}</option>', html=True)
        self.assertContains(form, f'<option value="{genre.pk}">{genre.name}</option>', html=True)
        response = self.client.post(add_url, {
            "title": "Ручное издание",
            "isbn": ISBN,
            "authors": [author.pk],
            "genres": [genre.pk],
        })
        self.assertEqual(response.status_code, 302)
        edition = Edition.objects.get(isbn=ISBN)
        self.assertEqual(edition.authors.get(), author)
        self.assertEqual(edition.genres.get(), genre)

        url = reverse("admin:catalog_isbnrequest_changelist")
        response = self.client.post(url, {"action": "link_existing", "index": 0, "_selected_action": [ticket.pk]})
        self.assertRedirects(response, url)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, IsbnRequest.Status.ADDED)
        self.assertEqual(ticket.edition_id, edition.pk)
        self.client.force_login(self.reader)
        catalog = self.client.get(reverse("catalog:index"), {"q": ISBN})
        self.assertContains(catalog, edition.title)
        self.assertContains(catalog, reverse("catalog:detail", args=[edition.pk]))


class CatalogDemoTests(TestCase):
    def test_loaddata_creates_30_editions_with_valid_isbns_and_cover_links(self):
        call_command("loaddata", "catalog_demo", stdout=StringIO())
        editions = Edition.objects.prefetch_related("authors", "genres")
        self.assertEqual(editions.count(), 30)
        self.assertEqual(editions.filter(language="Русский").count(), 15)
        self.assertEqual(editions.filter(language="Английский").count(), 15)
        self.assertGreaterEqual(Genre.objects.count(), 20)
        for edition in editions:
            self.assertEqual(normalize_isbn(edition.isbn), edition.isbn)
            self.assertTrue(edition.cover_path.startswith("https://"))
            self.assertTrue(edition.authors.all())
            self.assertTrue(edition.genres.all())
            if edition.language == "Русский":
                self.assertTrue(edition.isbn.startswith("9785"))

        edition = editions.get(isbn=BULGAKOV_ISBN)
        self.assertEqual(edition.publisher, "Азбука")
        self.assertEqual(edition.authors.get().name, "Михаил Булгаков")
        detail = self.client.get(reverse("catalog:detail", args=[edition.pk]))
        self.assertContains(detail, f'src="/static/catalog/covers/{edition.isbn}.webp"')

    def test_loading_twice_reuses_existing_named_rows_and_isbns(self):
        author = Author.objects.create(name="Михаил Булгаков")
        genre = Genre.objects.create(name="Классика")
        existing = Edition.objects.create(title="Существующая карточка", isbn=BULGAKOV_ISBN)
        unrelated = Edition.objects.create(title="Моё издание", isbn=ISBN, pk=9001)

        for _ in range(2):
            call_command("loaddata", "catalog_demo", stdout=StringIO())

        self.assertEqual(Edition.objects.count(), 31)
        existing.refresh_from_db()
        self.assertEqual(existing.title, "Мастер и Маргарита")
        self.assertEqual(existing.authors.get(), author)
        self.assertSetEqual(set(existing.genres.all()), {genre, Genre.objects.get(name="Фэнтези")})
        self.assertEqual(Author.objects.filter(name=author.name).count(), 1)
        self.assertEqual(Genre.objects.filter(name=genre.name).count(), 1)
        unrelated.refresh_from_db()
        self.assertEqual(unrelated.title, "Моё издание")
