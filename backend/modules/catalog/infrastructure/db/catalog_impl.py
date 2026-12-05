from django.contrib.staticfiles import finders
from django.core.paginator import Paginator
from django.db.models import Exists, F, Func, OuterRef, TextField, Value
from django.db.models.functions import Replace, StrIndex, Upper
from django.db.models.lookups import GreaterThan
from django.templatetags.static import static

from ...core.catalog_sort import CatalogSort, title_sort_key
from ...core.domain.author import Author, AuthorId
from ...core.domain.edition import Edition, EditionId, Genre
from ...core.domain.isbn import isbn10_equivalent
from ...core.ports.catalog_repo import EditionPage
from ...models import Author as AuthorModel
from ...models import Edition as EditionModel
from ...models import Genre as GenreModel


def register_catalog_functions(sender, connection, **kwargs) -> None:
    if connection.vendor == "sqlite":
        connection.connection.create_function("catalog_casefold", 1, str.casefold, deterministic=True)
        connection.connection.create_function("catalog_title_key", 1, title_sort_key, deterministic=True)


def _contains_term(field: str, term: str) -> GreaterThan:
    folded = Func(field, function="catalog_casefold", output_field=TextField())
    return GreaterThan(StrIndex(folded, Value(term)), Value(0))


class DjangoEditionRepository:
    def list_editions(
        self,
        *,
        page: int,
        page_size: int,
        order: CatalogSort,
        terms: tuple[str, ...] = (),
        year_from: int | None = None,
        year_to: int | None = None,
        author_ids: tuple[AuthorId, ...] = (),
        isbn: str = "",
        publishers: tuple[str, ...] = (),
        genres: tuple[Genre, ...] = (),
        languages: tuple[str, ...] = (),
    ) -> EditionPage:
        rows = EditionModel.objects.prefetch_related("authors", "genres")

        if year_from is not None:
            rows = rows.filter(publication_year__gte=year_from)
        if year_to is not None:
            rows = rows.filter(publication_year__lte=year_to)
        if author_ids:
            rows = rows.filter(authors__in=author_ids).distinct()
        if isbn:
            rows = rows.filter(isbn__contains=isbn)
        if publishers:
            rows = rows.filter(publisher__in=publishers)
        if genres:
            rows = rows.filter(genres__name__in=genres).distinct()
        if languages:
            rows = rows.filter(language__in=languages)

        for term in terms:
            matching_authors = EditionModel.authors.through.objects.filter(
                _contains_term("author__name", term), edition_id=OuterRef("pk"),
            )
            rows = rows.filter(_contains_term("title", term) | _contains_term("isbn", term) | Exists(matching_authors))

        title_key = Func("title", function="catalog_title_key", output_field=TextField())
        if order == CatalogSort.YEAR_ASC:
            rows = rows.order_by(F("publication_year").asc(nulls_last=True), title_key, "pk")
        elif order == CatalogSort.YEAR_DESC:
            rows = rows.order_by(F("publication_year").desc(nulls_last=True), title_key, "pk")
        elif order == CatalogSort.TITLE_DESC:
            rows = rows.order_by(title_key.desc(), "pk")
        else:
            rows = rows.order_by(title_key, "pk")

        paginator = Paginator(rows, page_size)
        selected = paginator.get_page(page)
        return EditionPage(
            editions=[self._to_domain(row) for row in selected.object_list],
            number=selected.number,
            total_pages=paginator.num_pages,
            total_editions=paginator.count,
            previous=selected.previous_page_number() if selected.has_previous() else None,
            next=selected.next_page_number() if selected.has_next() else None,
        )

    def get_edition(self, edition_id: EditionId) -> Edition | None:
        row = EditionModel.objects.prefetch_related("authors", "genres").filter(pk=edition_id).first()
        return self._to_domain(row) if row is not None else None

    def get_editions(self, edition_ids: tuple[EditionId, ...]) -> list[Edition]:
        rows = EditionModel.objects.filter(pk__in=edition_ids).prefetch_related("authors", "genres")
        return [self._to_domain(row) for row in rows]

    def find_by_isbn(self, isbn: str) -> EditionId | None:
        rows = EditionModel.objects.order_by("pk").values_list("pk", flat=True)
        edition_id = rows.filter(isbn=isbn).first()
        if edition_id is None:
            aliases = [isbn]
            legacy_isbn = isbn10_equivalent(isbn)
            if legacy_isbn is not None:
                aliases.append(legacy_isbn)
            without_hyphens = Replace(Upper("isbn"), Value("-"), Value(""), output_field=TextField())
            compact = Replace(without_hyphens, Value(" "), Value(""), output_field=TextField())
            edition_id = rows.alias(compact_isbn=compact).filter(compact_isbn__in=aliases).first()
        return EditionId(edition_id) if edition_id is not None else None

    def list_publishers(self) -> list[str]:
        rows = EditionModel.objects.exclude(publisher="").order_by("publisher")
        return list(rows.values_list("publisher", flat=True).distinct())

    def list_genres(self) -> list[Genre]:
        names = GenreModel.objects.order_by("name").values_list("name", flat=True)
        return [Genre(name) for name in names]

    def list_languages(self) -> list[str]:
        rows = EditionModel.objects.exclude(language="").order_by("language")
        return list(rows.values_list("language", flat=True).distinct())

    @staticmethod
    def _to_domain(row: EditionModel) -> Edition:
        cover_url = None
        cover_isbn = row.isbn.replace("-", "")
        if cover_isbn.isascii() and cover_isbn.isdecimal():
            asset_path = f"catalog/covers/{cover_isbn}.webp"
            if finders.find(asset_path):
                cover_url = static(asset_path)

        return Edition(
            edition_id=EditionId(row.pk),
            title=row.title,
            isbn=row.isbn,
            publication_year=row.publication_year,
            author_ids=tuple(AuthorId(author.pk) for author in row.authors.all()),
            genres=tuple(Genre(genre.name) for genre in row.genres.all()),
            publisher=row.publisher or None,
            language=row.language or None,
            page_count=row.page_count,
            annotation=row.annotation or None,
            cover_url=cover_url,
        )


class DjangoAuthorRepository:
    def list_authors(self, *, author_ids: tuple[AuthorId, ...] | None = None) -> list[Author]:
        rows = AuthorModel.objects.order_by("name", "pk")
        if author_ids is not None:
            rows = rows.filter(pk__in=author_ids)
        return [Author(AuthorId(pk), name) for pk, name in rows.values_list("pk", "name")]
