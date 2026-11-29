from dataclasses import dataclass
from typing import NewType


AccountId = NewType("AccountId", int)


@dataclass(frozen=True)
class Account:
    account_id: AccountId
    is_active: bool

    def can_sign_in(self, *, password_matches: bool) -> bool:
        return self.is_active and password_matches
