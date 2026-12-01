from typing import Protocol

from modules.accounts.core.domain.account import AccountId
from modules.catalog.core.domain.edition import EditionId


class BasketRepository(Protocol):
    def list_edition_ids(self, account_id: AccountId) -> tuple[EditionId, ...]: ...

    def contains(self, account_id: AccountId, edition_id: EditionId) -> bool: ...

    def add(self, account_id: AccountId, edition_id: EditionId) -> None: ...

    def remove(self, account_id: AccountId, edition_id: EditionId) -> None: ...
