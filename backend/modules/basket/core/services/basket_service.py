from modules.accounts.core.domain.account import AccountId
from modules.catalog.core.domain.edition import Edition, EditionId
from modules.catalog.core.services.catalog_service import CatalogService

from ..ports.basket_repo import BasketRepository


class BasketService:
    def __init__(self, repository: BasketRepository, catalog: CatalogService) -> None:
        self.repository = repository
        self.catalog = catalog

    def count(self, account_id: AccountId) -> int:
        return self.repository.count(account_id)

    def get_items(self, account_id: AccountId) -> list[tuple[Edition, str]]:
        edition_ids = self.list_edition_ids(account_id)
        if not edition_ids:
            return []

        editions = {edition.edition_id: edition for edition in self.catalog.get_editions(edition_ids)}
        author_ids = tuple({author_id for edition in editions.values() for author_id in edition.author_ids})
        author_names = {author.author_id: author.name for author in self.catalog.list_authors(author_ids=author_ids)}
        items = []
        for edition_id in edition_ids:
            edition = editions.get(edition_id)
            if edition is not None:
                names = ", ".join(author_names[author_id] for author_id in edition.author_ids if author_id in author_names)
                items.append((edition, names))
        return items

    def list_edition_ids(self, account_id: AccountId) -> tuple[EditionId, ...]:
        return self.repository.list_edition_ids(account_id)

    def contains(self, account_id: AccountId, edition_id: EditionId) -> bool:
        return self.repository.contains(account_id, edition_id)

    def add_edition(self, account_id: AccountId, edition_id: EditionId) -> bool:
        if self.catalog.get_edition(edition_id) is None:
            return False
        self.repository.add(account_id, edition_id)
        return True

    def remove_edition(self, account_id: AccountId, edition_id: EditionId) -> None:
        self.repository.remove(account_id, edition_id)
