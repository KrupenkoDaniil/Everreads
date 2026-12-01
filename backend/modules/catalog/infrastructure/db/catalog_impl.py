from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db.models import TextField, Value
from django.db.models.functions import Replace, Upper

from ...core.domain.author import Author, AuthorId
from ...core.domain.edition import Edition, EditionId, Genre
from ...core.domain.isbn import isbn10_equivalent
from ...models import Author as AuthorModel
from ...models import Edition as EditionModel
from ...models import Genre as GenreModel


_validate_cover_url = URLValidator(schemes=("http", "https"))
_cover_credits = {
    "standardebooks.org": "Иллюстрация к произведению от Standard Ebooks",
    "upload.wikimedia.org": "Иллюстрация к произведению из Wikimedia Commons",
}


class DjangoEditionRepository:
    def list_editions(
        self,
        *,
        terms: tuple[str, ...] = (),
        year_from: int | None = None,
        year_to: int | None = None,
        author_ids: tuple[AuthorId, ...] = (),
        isbn: str = "",
        publishers: tuple[str, ...] = (),
        genres: tuple[Genre, ...] = (),
        languages: tuple[str, ...] = (),
    ) -> list[Edition]:
        
        rows = EditionModel.objects.order_by("pk").prefetch_related("authors", "genres")

        if year_from is not None:
            rows = rows.filter(publication_year__gte=year_from)
        if year_to is not None:
            rows = rows.filter(publication_year__lte=year_to)
        if author_ids:
            rows = rows.filter(authors__in=author_ids).distinct() # Filter by author IDs and remove repetitions
        if isbn:
            rows = rows.filter(isbn__contains=isbn)
        if publishers:
            rows = rows.filter(publisher__in=publishers)
        if genres:
            rows = rows.filter(genres__name__in=genres).distinct()
        if languages:
            rows = rows.filter(language__in=languages)

        return [
            self._to_domain(row) # map for service to work with domain objects
            for row in rows
            if not terms or self._matches_terms(row, terms)
        ]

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

    # Find matches with words from input query     
    @staticmethod
    def _matches_terms(row: EditionModel, terms: tuple[str, ...]) -> bool:
        fields = (
            row.title.casefold(),
            row.isbn.casefold(),
            *(author.name.casefold() for author in row.authors.all()),
        )
        # If term is found in any field, return True for that term. If all terms are found, return True.
        return all(any(term in field for field in fields) for term in terms) 

    # Map database row to domain object
    @staticmethod
    def _to_domain(row: EditionModel) -> Edition:
        cover_url = row.cover_path.strip()
        try:
            _validate_cover_url(cover_url)
        except ValidationError:
            cover_url = None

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
            cover_credit=_cover_credits.get(urlsplit(cover_url).hostname) if cover_url else None,
        )


class DjangoAuthorRepository:
    def list_authors(self, *, author_ids: tuple[AuthorId, ...] | None = None) -> list[Author]:
        rows = AuthorModel.objects.order_by("name", "pk")
        if author_ids is not None:
            rows = rows.filter(pk__in=author_ids)
        return [Author(AuthorId(pk), name) for pk, name in rows.values_list("pk", "name")]
