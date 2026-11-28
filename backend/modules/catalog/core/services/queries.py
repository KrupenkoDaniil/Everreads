from ..domain.edition import Edition, EditionId
from ..ports.repositories import EditionRepository


class CatalogQueries:
    def __init__(self, repository: EditionRepository) -> None:
        self.repository = repository

    def list_editions(self, query: str = "") -> list[Edition]:
        terms = tuple(query.casefold().split())
        editions = self.repository.list_editions(terms=terms)
        return sorted(editions, key=lambda edition: edition.title.casefold())

    def get_edition(self, edition_id: EditionId) -> Edition | None:
        return self.repository.get_edition(edition_id)
