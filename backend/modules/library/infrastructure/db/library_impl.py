from modules.accounts.core.domain.account import AccountId
from modules.catalog.core.domain.edition import EditionId

from ...models import LibraryEntry


class DjangoLibraryRepository:
    def list_entries(self, account_id: AccountId) -> tuple[tuple[int, EditionId], ...]:
        rows = LibraryEntry.objects.filter(account_id=account_id).values_list("pk", "edition_id")
        return tuple((entry_id, EditionId(edition_id)) for entry_id, edition_id in rows)

    def contains(self, account_id: AccountId, edition_id: EditionId) -> bool:
        return LibraryEntry.objects.filter(account_id=account_id, edition_id=edition_id).exists()

    def add(self, account_id: AccountId, edition_id: EditionId) -> None:
        LibraryEntry.objects.get_or_create(account_id=account_id, edition_id=edition_id)

    def remove(self, account_id: AccountId, entry_id: int) -> None:
        LibraryEntry.objects.filter(account_id=account_id, pk=entry_id).delete()
