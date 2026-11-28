from django.test import TestCase
from django.urls import reverse

from ..core.domain.edition import Edition
from ..models import Author as AuthorModel
from ..models import Edition as EditionModel
from ..models import Genre as GenreModel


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

    def test_guest_can_combine_search_with_year_filter(self):
        title = "Ведьмак. Последнее желание"
        early = EditionModel.objects.create(title=title, isbn="9785171000019", publication_year=2022)
        late = EditionModel.objects.create(title=title, isbn="9785171000064", publication_year=2025)
        unknown = EditionModel.objects.create(title=title, isbn="9785171000026")
        EditionModel.objects.create(title="Другая книга", isbn="9785171000033", publication_year=2025)
        url = reverse("catalog:index")

        cases = (
            ({"from": "2025", "to": "2025"}, [late.pk]),
            ({"from": "2024"}, [late.pk]),
            ({"to": "2022"}, [early.pk]),
            ({}, [early.pk, late.pk, unknown.pk]),
        )
        for years, expected in cases:
            with self.subTest(years=years):
                response = self.client.get(url, {"q": "Ведьмак", **years})

                self.assertEqual(response.status_code, 200)
                self.assertEqual([edition.edition_id for edition in response.context["editions"]], expected)

    def test_invalid_year_filter_shows_field_error(self):
        url = reverse("catalog:index")
        cases = (
            ({"from": "текст"}, "from"),
            ({"from": "2025", "to": "2022"}, "to"),
        )
        for years, invalid_field in cases:
            with self.subTest(years=years):
                response = self.client.get(url, years)

                self.assertContains(response, "Исправьте параметры каталога")
                self.assertIn(invalid_field, response.context["catalog_filter"].errors)

    def test_author_filter_combines_alternatives_without_duplicate_editions(self):
        first = AuthorModel.objects.create(name="Первый автор")
        second = AuthorModel.objects.create(name="Второй автор")
        title = "Ведьмак. Последнее желание"
        shared = EditionModel.objects.create(title=title, isbn="9785171000019", publication_year=2025)
        shared.authors.add(first, second)
        solo = EditionModel.objects.create(title=title, isbn="9785171000064", publication_year=2025)
        solo.authors.add(second)
        older = EditionModel.objects.create(title=title, isbn="9785171000026", publication_year=2022)
        older.authors.add(first)
        unrelated = EditionModel.objects.create(
            title="Другая книга", isbn="9785171000033", publication_year=2025
        )
        unrelated.authors.add(first)
        EditionModel.objects.create(title=title, isbn="9785171000040", publication_year=2025)

        response = self.client.get(
            reverse("catalog:index"), {"q": "Ведьмак", "from": "2025", "author": [first.pk, second.pk]}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([edition.edition_id for edition in response.context["editions"]], [shared.pk, solo.pk])
        self.assertEqual(response.context["active_filters"]["author"], [first.pk, second.pk])
        for author in (first, second):
            self.assertContains(response, f'type="hidden" name="author" value="{author.pk}"')

    def test_unknown_author_filter_shows_field_error(self):
        response = self.client.get(reverse("catalog:index"), {"author": "99999"})

        self.assertContains(response, "Исправьте параметры каталога")
        self.assertIn("author", response.context["catalog_filter"].errors)

    def test_isbn_filter_combines_with_search_and_accepts_separators(self):
        target = EditionModel.objects.create(title="Ведьмак", isbn="9785171000064", publication_year=2025)
        EditionModel.objects.create(title="Ведьмак 00064", isbn="9785171000019", publication_year=2025)
        url = reverse("catalog:index")
        cases = (
            ({"isbn": "00064"}, [target.pk]),
            ({"isbn": "978-5 171-00006-4", "q": "Ведьмак", "from": "2025"}, [target.pk]),
            ({"isbn": "00064", "q": "Ведьмак", "to": "2024"}, []),
        )
        for filters, expected in cases:
            with self.subTest(filters=filters):
                response = self.client.get(url, filters)

                self.assertEqual(response.status_code, 200)
                self.assertEqual([edition.edition_id for edition in response.context["editions"]], expected)

    def test_guest_can_sort_editions_by_title_and_year(self):
        early = EditionModel.objects.create(title="Жук", isbn="9785171000019", publication_year=2022)
        spruce = EditionModel.objects.create(title="Ёлка", isbn="9785171000064", publication_year=2025)
        fir = EditionModel.objects.create(title="ель", isbn="9785171000026", publication_year=2025)
        undated = EditionModel.objects.create(title="Астра", isbn="9785171000033")
        url = reverse("catalog:index")

        cases = (
            ("", [undated, fir, spruce, early]),
            ("titleAsc", [undated, fir, spruce, early]),
            ("titleDesc", [early, spruce, fir, undated]),
            ("yearAsc", [early, fir, spruce, undated]),
            ("yearDesc", [fir, spruce, early, undated]),
        )
        for order, expected in cases:
            with self.subTest(order=order):
                response = self.client.get(url, {"sort": order})

                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [edition.edition_id for edition in response.context["editions"]],
                    [edition.pk for edition in expected],
                )
                self.assertNotContains(response, "Сбросить фильтры")

    def test_sorting_keeps_search_and_filters(self):
        older = EditionModel.objects.create(title="Sample", isbn="9785171000019", publication_year=2022)
        later = EditionModel.objects.create(title="Sample", isbn="9785171000064", publication_year=2025)
        EditionModel.objects.create(title="Sample", isbn="9785171000026", publication_year=2020)

        response = self.client.get(reverse("catalog:index"), {"q": "Sample", "from": "2022", "sort": "yearDesc"})

        self.assertEqual([edition.edition_id for edition in response.context["editions"]], [later.pk, older.pk])
        self.assertContains(response, 'href="/catalog/?q=Sample&amp;sort=yearDesc"')

    def test_unknown_sort_shows_field_error(self):
        response = self.client.get(reverse("catalog:index"), {"sort": "unexpected"})

        self.assertContains(response, "Исправьте параметры каталога")
        self.assertIn("sort", response.context["catalog_filter"].errors)

    def test_publisher_filter_combines_with_search_and_year(self):
        first = EditionModel.objects.create(
            title="Ведьмак", isbn="9785171000019", publication_year=2022, publisher="АСТ"
        )
        second = EditionModel.objects.create(
            title="Ведьмак", isbn="9785171000064", publication_year=2025, publisher="Азбука"
        )
        unknown = EditionModel.objects.create(title="Ведьмак", isbn="9785171000026", publication_year=2025)
        EditionModel.objects.create(title="Другая книга", isbn="9785171000033", publication_year=2025, publisher="АСТ")
        url = reverse("catalog:index")

        cases = (
            ({}, [first.pk, second.pk, unknown.pk]),
            ({"publisher": ["АСТ", "Азбука"]}, [first.pk, second.pk]),
            ({"publisher": ["АСТ", "Азбука"], "from": 2024}, [second.pk]),
        )
        for filters, expected in cases:
            with self.subTest(filters=filters):
                response = self.client.get(url, {"q": "Ведьмак", **filters})

                self.assertEqual(response.status_code, 200)
                self.assertEqual([edition.edition_id for edition in response.context["editions"]], expected)
                options = response.context["catalog_filter"].fields["publisher"].choices
                self.assertEqual(set(options), {("АСТ", "АСТ"), ("Азбука", "Азбука")})

        detail = self.client.get(reverse("catalog:detail", kwargs={"edition_id": second.pk}))
        self.assertContains(detail, "<dd>Азбука</dd>")
        detail_without_publisher = self.client.get(reverse("catalog:detail", kwargs={"edition_id": unknown.pk}))
        self.assertNotContains(detail_without_publisher, "<dt>Издательство</dt>")

    def test_multiple_genres_filter_editions_without_duplicates(self):
        fantasy = GenreModel.objects.create(name="Фэнтези")
        science_fiction = GenreModel.objects.create(name="Фантастика")
        shared = EditionModel.objects.create(title="Ведьмак", isbn="9785171000064", publication_year=2025)
        shared.genres.add(fantasy, science_fiction)
        single = EditionModel.objects.create(title="Ведьмак", isbn="9785171000026", publication_year=2025)
        single.genres.add(fantasy)
        older = EditionModel.objects.create(title="Ведьмак", isbn="9785171000019", publication_year=2022)
        older.genres.add(science_fiction)
        EditionModel.objects.create(title="Ведьмак", isbn="9785171000033", publication_year=2025)

        response = self.client.get(
            reverse("catalog:index"),
            {"q": "Ведьмак", "from": 2025, "genre": [fantasy.name, science_fiction.name]},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([edition.edition_id for edition in response.context["editions"]], [shared.pk, single.pk])
        self.assertEqual(set(response.context["editions"][0].genres), {fantasy.name, science_fiction.name})

        detail = self.client.get(reverse("catalog:detail", kwargs={"edition_id": shared.pk}))
        self.assertContains(detail, "<dt>Жанры</dt>")
        self.assertContains(detail, fantasy.name)
        self.assertContains(detail, science_fiction.name)

    def test_language_filter_and_card_use_saved_details(self):
        russian = EditionModel.objects.create(
            title="Ведьмак",
            isbn="9785171000019",
            publication_year=2022,
            language="Русский",
            page_count=352,
            annotation="Первый абзац.\n\nВторой <абзац>.",
        )
        english = EditionModel.objects.create(
            title="Ведьмак", isbn="9785171000064", publication_year=2025, language="Английский"
        )
        unknown = EditionModel.objects.create(title="Ведьмак", isbn="9785171000033")
        url = reverse("catalog:index")
        cases = (
            ({}, [russian.pk, english.pk, unknown.pk]),
            ({"language": ["Английский", "Русский"]}, [russian.pk, english.pk]),
            ({"language": ["Английский", "Русский"], "from": 2024}, [english.pk]),
        )
        for filters, expected in cases:
            with self.subTest(filters=filters):
                response = self.client.get(url, {"q": "Ведьмак", **filters})

                self.assertEqual(response.status_code, 200)
                self.assertEqual([edition.edition_id for edition in response.context["editions"]], expected)
                options = response.context["catalog_filter"].fields["language"].choices
                self.assertEqual(set(options), {("Английский", "Английский"), ("Русский", "Русский")})

        detail = self.client.get(reverse("catalog:detail", kwargs={"edition_id": russian.pk}))
        self.assertContains(detail, "<dd>Русский</dd>")
        self.assertContains(detail, "<dd>352 стр.</dd>")
        self.assertContains(detail, "<p>Первый абзац.</p>")
        self.assertContains(detail, "<p>Второй &lt;абзац&gt;.</p>")

        empty = self.client.get(reverse("catalog:detail", kwargs={"edition_id": unknown.pk}))
        self.assertNotContains(empty, "<dt>Язык</dt>")
        self.assertNotContains(empty, "<dt>Объём</dt>")
        self.assertNotContains(empty, "<h2>Аннотация</h2>")

    def test_catalog_and_detail_show_authors_and_cover_state(self):
        book = EditionModel.objects.create(
            title="Пикник на обочине",
            isbn="9785171000033",
            cover_path="catalog/covers/roadside-picnic.png",
        )
        first = AuthorModel.objects.create(name="Аркадий Стругацкий")
        second = AuthorModel.objects.create(name="Борис Стругацкий")
        book.authors.add(first, second)
        incomplete = EditionModel.objects.create(title="Другая книга", isbn="9785171000064")

        catalog = self.client.get(reverse("catalog:index"))
        self.assertTemplateUsed(catalog, "catalog/_cover.html")
        self.assertContains(catalog, 'src="/static/catalog/covers/roadside-picnic.png"')
        self.assertContains(catalog, 'class="edition-authors"', count=1)
        self.assertContains(catalog, "Без обложки", count=1)

        detail = self.client.get(reverse("catalog:detail", kwargs={"edition_id": book.pk}))
        self.assertContains(detail, 'src="/static/catalog/covers/roadside-picnic.png"')
        self.assertContains(detail, first.name)
        self.assertContains(detail, second.name)
        self.assertNotContains(detail, "Без обложки")

        empty = self.client.get(reverse("catalog:detail", kwargs={"edition_id": incomplete.pk}))
        self.assertContains(empty, "Без обложки")
        self.assertNotContains(empty, "<img")
        self.assertNotContains(empty, 'class="edition-authors"')

    def test_missing_edition_returns_404(self):
        url = reverse("catalog:detail", kwargs={"edition_id": 99999})

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)
