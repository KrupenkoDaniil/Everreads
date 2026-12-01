from collections.abc import Callable

from ..domain.account import AccountId
from ..ports.account_repo import PasswordResetCandidate, PasswordResetRepository


def request_password_reset(
    email: str,
    *,
    repository: PasswordResetRepository,
    send_link: Callable[[str, AccountId, str], None],
) -> None:
    candidate = repository.find_for_password_reset(email)
    if candidate is not None:
        send_link(candidate.email, candidate.account_id, candidate.make_reset_proof())


def reset_password(candidate: PasswordResetCandidate, proof: str, password: str) -> bool:
    return candidate.can_reset_password(proof) and candidate.change_password(password)
