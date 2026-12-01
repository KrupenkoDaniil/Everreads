from collections.abc import Callable

from ..domain.edition import EditionId
from ..domain.isbn import normalize_isbn
from ..domain.isbn_request import LookupAttempt
from ..ports.catalog_repo import EditionRepository
from ..ports.isbn_repo import IsbnRequestRepository


class IsbnRequestService:
    def __init__(
        self,
        editions: EditionRepository,
        lookup: Callable[[str], LookupAttempt],
    ) -> None:
        self.editions = editions
        self.lookup = lookup

    def request_edition(
        self, isbn: str, requester_id: int, requests: IsbnRequestRepository
    ) -> EditionId | None:
        isbn = normalize_isbn(isbn)
        existing = self.editions.find_by_isbn(isbn)
        if existing is not None:
            return existing
        request_id = requests.create_request(requester_id, isbn)
        self.process_request(request_id, isbn, requests)
        return None

    def process_request(self, request_id: int, isbn: str, requests: IsbnRequestRepository) -> EditionId | None:
        attempts = (self.lookup(isbn),) if self.editions.find_by_isbn(isbn) is None else ()
        return requests.complete_request(request_id, isbn, attempts)
