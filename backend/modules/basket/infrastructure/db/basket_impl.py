from modules.accounts.core.domain.account import AccountId
from modules.catalog.core.domain.edition import EditionId

from ...models import BasketItem


class DjangoBasketRepository:
    def count(self, account_id: AccountId) -> int:
        return BasketItem.objects.filter(account_id=account_id).count()

    def list_edition_ids(self, account_id: AccountId) -> tuple[EditionId, ...]:
        ids = BasketItem.objects.filter(account_id=account_id).order_by("-pk").values_list("edition_id", flat=True)
        return tuple(EditionId(edition_id) for edition_id in ids)

    def contains(self, account_id: AccountId, edition_id: EditionId) -> bool:
        return BasketItem.objects.filter(account_id=account_id, edition_id=edition_id).exists()

    def add(self, account_id: AccountId, edition_id: EditionId) -> None:
        BasketItem.objects.get_or_create(account_id=account_id, edition_id=edition_id)

    def remove(self, account_id: AccountId, edition_id: EditionId) -> None:
        BasketItem.objects.filter(account_id=account_id, edition_id=edition_id).delete()
