from collections.abc import Callable

from ..ports.account_repo import AccountRepository, SignInCandidate


# Not a class for simplicity, but could be refactored into one if needed for dependency injection or state management.
def sign_in[CandidateT: SignInCandidate](
    identifier: str,
    password: str,
    *,
    repository: AccountRepository[CandidateT],
    hash_password: Callable[[str], str],
) -> CandidateT | None:
    candidate = repository.find_for_sign_in(identifier)
    if candidate is None:
        # Do comparable password hashing work when no unique account is found.
        hash_password(password)
        return None

    if candidate.account.can_sign_in(password_matches=candidate.check_password(password)):
        return candidate
    return None
