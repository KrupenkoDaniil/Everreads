from ..domain.author import Author, AuthorId
from ..domain.edition import Edition, EditionId
from ..ports.repositories import AuthorRepository, EditionRepository


class CatalogQueries:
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
    ) -> list[Edition]:
        terms = tuple(query.casefold().split())
        editions = self.repository.list_editions(
            terms=terms,
            year_from=year_from,
            year_to=year_to,
            author_ids=author_ids,
            isbn=isbn,
        )
        return sorted(editions, key=lambda edition: edition.title.casefold())

    def get_edition(self, edition_id: EditionId) -> Edition | None:
        return self.repository.get_edition(edition_id)

    def list_authors(self) -> list[Author]:
        return list(self.authors.list_authors())
