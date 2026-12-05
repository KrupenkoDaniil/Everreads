from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils.html import escape

from ..core.domain.edition import Edition
from ..models import Author as AuthorModel
from ..models import Edition as EditionModel
from ..models import Genre as GenreModel


class CatalogViewTests(TestCase):
    def test_pagination_slices_the_filtered_and_sorted_database_query(self):
        editions = EditionModel.objects.bulk_create([
            EditionModel(title=f"Каталог {index:02d}", isbn=f"97851710{index:05d}", publication_year=2025)
            for index in range(25)
        ])
        EditionModel.objects.create(title="Каталог исключён", isbn="9785171000100", publication_year=2024)
        url = reverse("catalog:index")
        filters = {"q": "каталог", "from": 2025, "sort": "titleDesc"}

        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(url, {**filters, "page": 2})

        self.assertEqual(
            [edition.edition_id for edition in response.context["editions"]],
            [row.pk for row in reversed(editions[1:13])],
        )
        self.assertEqual(response.context["page"].total_editions, 25)
        self.assertContains(response, "Страница 2 из 3")
        next_url = reverse("catalog:index", query={**filters, "page": 3}).removeprefix(url)
        self.assertContains(response, f'href="{escape(next_url)}"')
        self.assertTrue(any("LIMIT 12 OFFSET 12" in query["sql"] for query in queries))

    def test_live_search_returns_only_the_catalog_fragment(self):
        edition = EditionModel.objects.create(title="Ведьмак", isbn="9785171000019")
        url = reverse("catalog:index")

        response = self.client.get(url, {"q": "ВЕДЬМАК"}, HTTP_ACCEPT="text/vnd.everreads.catalog-results+html")

        self.assertTemplateUsed(response, "catalog/_results.html")
        self.assertTemplateNotUsed(response, "base.html")
        self.assertEqual(response.headers["Content-Type"], "text/vnd.everreads.catalog-results+html")
        self.assertIn("Accept", response.headers["Vary"])
        self.assertContains(response, reverse("catalog:detail", args=[edition.pk]))
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, "Найдено изданий: 1.")

    def test_demo_catalog_uses_local_webp_covers_with_lazy_loading(self):
        call_command("loaddata", "catalog_demo", verbosity=0)
        source_urls = dict(EditionModel.objects.values_list("isbn", "cover_path"))
        url = reverse("catalog:index")
        for number, expected_count in ((1, 12), (2, 12), (3, 6)):
            with self.subTest(page=number):
                catalog = self.client.get(url, {"page": number})
                self.assertContains(catalog, 'loading="lazy"', count=expected_count)
                for edition in catalog.context["editions"]:
                    self.assertContains(catalog, f'src="/static/catalog/covers/{edition.isbn}.webp"')
                    self.assertNotContains(catalog, source_urls[edition.isbn])

        book = EditionModel.objects.get(isbn="9785001393856")
        book.cover_path = ""
        book.save(update_fields=["cover_path"])
        detail = self.client.get(reverse("catalog:detail", args=[book.pk]))
        self.assertContains(detail, f'src="/static/catalog/covers/{book.isbn}.webp"')
        self.assertContains(detail, 'loading="lazy"', count=1)
        self.assertNotContains(detail, source_urls[book.isbn])

    def test_guest_can_open_catalog(self):
        title = "Ведьмак. Последнее желание"
        first = EditionModel.objects.create(title=title, isbn="9785171000019", publication_year=2022)
        second = EditionModel.objects.create(title=title, isbn="9785171000064", publication_year=2025)
        author = AuthorModel.objects.create(name="Анджей Сапковский")
        first.authors.add(author)
        second.authors.add(author)
        catalog_url = reverse("catalog:index")

        response = self.client.get(catalog_url)

        self.assertTemplateUsed(response, "catalog/index.html")
        self.assertTemplateUsed(response, "base.html")

        editions = response.context["editions"]
        self.assertIsInstance(editions[0], Edition)
        self.assertIsInstance(editions[1], Edition)
        self.assertEqual([edition.edition_id for edition in editions], [first.pk, second.pk])
        self.assertEqual(editions[0].author_ids, (author.pk,))
        self.assertEqual(editions[1].author_ids, (author.pk,))

        results = self.client.get(catalog_url, {"q": "сапковский ВЕДЬМАК"})
        self.assertCountEqual([edition.edition_id for edition in results.context["editions"]], [first.pk, second.pk])
        self.assertContains(results, f'<h3 title="{title}">{title}</h3>', count=2, html=True)
        self.assertContains(results, "Нет оценок", count=2)

        for item in (first, second):
            with self.subTest(edition_id=item.pk):
                self.assertContains(results, f'<p class="card-year">{item.publication_year}</p>', html=True)
                url = reverse("catalog:detail", kwargs={"edition_id": item.pk})
                self.assertContains(results, f'href="{url}"')

                detail = self.client.get(url)
                self.assertTemplateUsed(detail, "catalog/detail.html")
                self.assertContains(detail, item.isbn)
                self.assertContains(detail, f"<dd>{item.publication_year}</dd>")
                self.assertContains(detail, "Нет оценок")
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

    def test_empty_catalog_has_its_own_message(self):
        response = self.client.get(reverse("catalog:index"))

        self.assertContains(response, "В каталоге пока нет изданий.")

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
            ({"from": "2026"}, []),
            ({}, [early.pk, late.pk, unknown.pk]),
        )
        for years, expected in cases:
            with self.subTest(years=years):
                response = self.client.get(url, {"q": "Ведьмак", **years})

                self.assertEqual(response.status_code, 200)
                self.assertEqual([edition.edition_id for edition in response.context["editions"]], expected)
                if not expected:
                    self.assertContains(response, "Нет изданий, подходящих под выбранные условия.")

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

    def test_author_and_genre_groups_must_both_match(self):
        first = AuthorModel.objects.create(name="Первый автор")
        second = AuthorModel.objects.create(name="Второй автор")
        fantasy = GenreModel.objects.create(name="Фэнтези")
        adventure = GenreModel.objects.create(name="Приключения")
        first_match = EditionModel.objects.create(title="Первая книга", isbn="9785171000019")
        first_match.authors.add(first)
        first_match.genres.add(fantasy)
        second_match = EditionModel.objects.create(title="Вторая книга", isbn="9785171000026")
        second_match.authors.add(second)
        second_match.genres.add(adventure)
        author_only = EditionModel.objects.create(title="Совпадает автор", isbn="9785171000033")
        author_only.authors.add(first)
        genre_only = EditionModel.objects.create(title="Совпадает жанр", isbn="9785171000040")
        genre_only.genres.add(adventure)

        response = self.client.get(
            reverse("catalog:index"),
            {"author": [first.pk, second.pk], "genre": [fantasy.name, adventure.name]},
        )

        self.assertEqual(response.status_code, 200)
        self.assertCountEqual(
            [edition.edition_id for edition in response.context["editions"]],
            [first_match.pk, second_match.pk],
        )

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

    def test_search_defaults_to_title_order(self):
        last = EditionModel.objects.create(title="Ведьмак. Последнее желание", isbn="9785171000019")
        first = EditionModel.objects.create(title="Ведьмак. Меч предназначения", isbn="9785171000026")

        response = self.client.get(reverse("catalog:index"), {"q": "Ведьмак"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual([edition.edition_id for edition in response.context["editions"]], [first.pk, last.pk])

    def test_resetting_filters_keeps_search_and_sorting(self):
        older = EditionModel.objects.create(title="Sample", isbn="9785171000019", publication_year=2022)
        later = EditionModel.objects.create(title="Sample", isbn="9785171000064", publication_year=2025)
        before_year_filter = EditionModel.objects.create(title="Sample", isbn="9785171000026", publication_year=2020)
        EditionModel.objects.create(title="Other book", isbn="9785171000033", publication_year=2023)

        response = self.client.get(reverse("catalog:index"), {"q": "Sample", "from": "2022", "sort": "yearDesc"})

        self.assertEqual([edition.edition_id for edition in response.context["editions"]], [later.pk, older.pk])
        reset_url = reverse("catalog:index", query={"q": "Sample", "sort": "yearDesc"})
        self.assertContains(response, f'href="{escape(reset_url)}"')

        after_reset = self.client.get(reset_url)

        self.assertEqual(after_reset.status_code, 200)
        self.assertFalse(after_reset.context["has_filters"])
        self.assertEqual(
            [edition.edition_id for edition in after_reset.context["editions"]],
            [later.pk, older.pk, before_year_filter.pk],
        )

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
            cover_path="https://covers.example.test/roadside-picnic.png",
        )
        first = AuthorModel.objects.create(name="Аркадий Стругацкий")
        second = AuthorModel.objects.create(name="Борис Стругацкий")
        book.authors.add(first, second)
        incomplete = EditionModel.objects.create(
            title="Другая книга", isbn="9785171000064", cover_path="catalog/covers/old.png"
        )
        cover_src = 'src="https://covers.example.test/roadside-picnic.png"'

        catalog = self.client.get(reverse("catalog:index"))
        self.assertTemplateUsed(catalog, "catalog/_cover.html")
        self.assertNotContains(catalog, cover_src)
        self.assertContains(catalog, f">{first.name}, {second.name}</p>", count=1)
        self.assertContains(catalog, "Без обложки", count=2)

        detail = self.client.get(reverse("catalog:detail", kwargs={"edition_id": book.pk}))
        self.assertNotContains(detail, cover_src)
        self.assertContains(detail, first.name)
        self.assertContains(detail, second.name)
        self.assertContains(detail, "Без обложки")

        empty = self.client.get(reverse("catalog:detail", kwargs={"edition_id": incomplete.pk}))
        self.assertContains(empty, "Без обложки")
        self.assertNotContains(empty, cover_src)
        self.assertNotContains(empty, "edition-authors")

    def test_missing_edition_returns_404(self):
        url = reverse("catalog:detail", kwargs={"edition_id": 99999})

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)
