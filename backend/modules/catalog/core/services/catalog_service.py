from unicodedata import normalize

from ..catalog_sort import CatalogSort
from ..domain.author import Author, AuthorId
from ..domain.edition import Edition, EditionId, Genre
from ..ports.catalog_repo import AuthorRepository, EditionRepository


_RUSSIAN_ALPHABET = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
_TITLE_COLLATION = str.maketrans(_RUSSIAN_ALPHABET, "".join(sorted(_RUSSIAN_ALPHABET)))


def _title_key(edition: Edition) -> str:
    return normalize("NFC", edition.title.casefold()).translate(_TITLE_COLLATION)


class CatalogService:
    def __init__(self, repository: EditionRepository, authors: AuthorRepository) -> None:
        self.repository = repository
        self.authors = authors

    def list_editions(
        self,
        query: str = "",
        *,
        year_from: int | None = None,
        year_to: int | None = None,
        author_ids: tuple[AuthorId, ...] = (),
        isbn: str = "",
        publishers: tuple[str, ...] = (),
        genres: tuple[Genre, ...] = (),
        languages: tuple[str, ...] = (),
        order: CatalogSort = CatalogSort.TITLE_ASC,
    ) -> list[Edition]:
        terms = tuple(query.casefold().split())
        editions = self.repository.list_editions(
            terms=terms,
            year_from=year_from,
            year_to=year_to,
            author_ids=author_ids,
            isbn=isbn,
            publishers=publishers,
            genres=genres,
            languages=languages,
        )
        if order in (CatalogSort.YEAR_ASC, CatalogSort.YEAR_DESC):
            direction = -1 if order == CatalogSort.YEAR_DESC else 1

            def year_key(edition: Edition) -> tuple[bool, int, str]:
                year = edition.publication_year
                return (year is None, 0 if year is None else direction * year, _title_key(edition))

            return sorted(editions, key=year_key)
        return sorted(editions, key=_title_key, reverse=order == CatalogSort.TITLE_DESC)

    def get_edition(self, edition_id: EditionId) -> Edition | None:
        return self.repository.get_edition(edition_id)

    def get_editions(self, edition_ids: tuple[EditionId, ...]) -> list[Edition]:
        return list(self.repository.get_editions(edition_ids))

    def list_publishers(self) -> list[str]:
        return list(self.repository.list_publishers())

    def list_genres(self) -> list[Genre]:
        return list(self.repository.list_genres())

    def list_languages(self) -> list[str]:
        return list(self.repository.list_languages())

    def list_authors(self, *, author_ids: tuple[AuthorId, ...] | None = None) -> list[Author]:
        return list(self.authors.list_authors(author_ids=author_ids))
