from ..catalog_sort import CatalogSort
from ..domain.author import Author, AuthorId
from ..domain.edition import Edition, EditionId, Genre
from ..ports.catalog_repo import AuthorRepository, EditionPage, EditionRepository


class CatalogService:
    page_size = 12

    def __init__(self, repository: EditionRepository, authors: AuthorRepository) -> None:
        self.repository = repository
        self.authors = authors

    def list_editions(
        self,
        query: str = "",
        *,
        page: int = 1,
        year_from: int | None = None,
        year_to: int | None = None,
        author_ids: tuple[AuthorId, ...] = (),
        isbn: str = "",
        publishers: tuple[str, ...] = (),
        genres: tuple[Genre, ...] = (),
        languages: tuple[str, ...] = (),
        order: CatalogSort = CatalogSort.TITLE_ASC,
    ) -> EditionPage:
        terms = tuple(query.casefold().split())
        return self.repository.list_editions(
            page=page,
            page_size=self.page_size,
            order=order,
            terms=terms,
            year_from=year_from,
            year_to=year_to,
            author_ids=author_ids,
            isbn=isbn,
            publishers=publishers,
            genres=genres,
            languages=languages,
        )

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
