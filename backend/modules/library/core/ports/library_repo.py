from typing import Protocol

from modules.accounts.core.domain.account import AccountId
from modules.catalog.core.domain.edition import EditionId


class LibraryRepository(Protocol):
    def list_entries(self, account_id: AccountId) -> tuple[tuple[int, EditionId], ...]: ...

    def contains(self, account_id: AccountId, edition_id: EditionId) -> bool: ...

    def add(self, account_id: AccountId, edition_id: EditionId) -> None: ...

    def remove(self, account_id: AccountId, entry_id: int) -> None: ...
