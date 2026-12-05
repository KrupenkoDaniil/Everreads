from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from ..catalog_sort import CatalogSort
from ..domain.author import Author, AuthorId
from ..domain.edition import Edition, EditionId, Genre


@dataclass(frozen=True)
class EditionPage:
    editions: list[Edition]
    number: int
    total_pages: int
    total_editions: int
    previous: int | None
    next: int | None


class EditionRepository(Protocol):
    def list_editions(
        self,
        *,
        page: int,
        page_size: int,
        order: CatalogSort,
        terms: tuple[str, ...] = (), # search queries
        # filters
        year_from: int | None = None, 
        year_to: int | None = None,
        author_ids: tuple[AuthorId, ...] = (),
        isbn: str = "",
        publishers: tuple[str, ...] = (),
        genres: tuple[Genre, ...] = (),
        languages: tuple[str, ...] = (),
    ) -> EditionPage: ...

    def get_edition(self, edition_id: EditionId) -> Edition | None: ...

    def get_editions(self, edition_ids: tuple[EditionId, ...]) -> Iterable[Edition]: ...

    def find_by_isbn(self, isbn: str) -> EditionId | None: ...

    def list_publishers(self) -> Iterable[str]: ...

    def list_genres(self) -> Iterable[Genre]: ...

    def list_languages(self) -> Iterable[str]: ...


class AuthorRepository(Protocol):
    def list_authors(self, *, author_ids: tuple[AuthorId, ...] | None = None) -> Iterable[Author]: ...
