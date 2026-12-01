from modules.accounts.core.domain.account import AccountId
from modules.catalog.core.domain.edition import Edition, EditionId
from modules.catalog.core.services.catalog_service import CatalogService

from ..ports.library_repo import LibraryRepository


class LibraryService:
    def __init__(self, repository: LibraryRepository, catalog: CatalogService) -> None:
        self.repository = repository
        self.catalog = catalog

    def list_entries(self, account_id: AccountId) -> list[tuple[int, Edition]]:
        entries = self.repository.list_entries(account_id)
        edition_ids = tuple(edition_id for _, edition_id in entries)
        editions = {edition.edition_id: edition for edition in self.catalog.get_editions(edition_ids)}
        return [(entry_id, editions[edition_id]) for entry_id, edition_id in entries if edition_id in editions]

    def list_edition_ids(self, account_id: AccountId) -> tuple[EditionId, ...]:
        return tuple(edition_id for _, edition_id in self.repository.list_entries(account_id))

    def contains(self, account_id: AccountId, edition_id: EditionId) -> bool:
        return self.repository.contains(account_id, edition_id)

    def add_edition(self, account_id: AccountId, edition_id: EditionId) -> bool:
        if self.catalog.get_edition(edition_id) is None:
            return False
        self.repository.add(account_id, edition_id)
        return True

    def remove_entry(self, account_id: AccountId, entry_id: int) -> None:
        self.repository.remove(account_id, entry_id)
