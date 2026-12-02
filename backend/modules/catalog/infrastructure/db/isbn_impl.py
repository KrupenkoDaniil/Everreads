from django.db import transaction
from django.db.models import F

from ...core.domain.edition import EditionId
from ...core.domain.isbn_request import LookupAttempt
from ...models import IsbnRequest, IsbnRequestAttempt
from .catalog_impl import DjangoEditionRepository

class DjangoIsbnRequestRepository:
    def create_request(self, requester_id: int, isbn: str) -> int:
        request = IsbnRequest.objects.create(requester_id=requester_id, isbn=isbn)
        return request.pk

    # This method is called when a request is completed, either successfully or unsuccessfully. 
    # It updates the request's status and appends the lookup attempts to the request's history. 
    # If the request was already completed by another process, it returns the edition ID if available.
    @transaction.atomic
    def complete_request(self, request_id: int, isbn: str, attempts: tuple[LookupAttempt, ...]) -> EditionId | None:
        request = IsbnRequest.objects.filter(pk=request_id, isbn=isbn)
        active = request.filter(status__in=(IsbnRequest.Status.PENDING, IsbnRequest.Status.REVIEW))
        # Claim the row before completing the request and appending its history.
        if not active.update(status=F("status")):
            edition_id = request.values_list("edition_id", flat=True).first()
            return EditionId(edition_id) if edition_id is not None else None

        edition_id = DjangoEditionRepository().find_by_isbn(isbn)

        request.update(
            edition_id=edition_id,
            status=IsbnRequest.Status.ADDED if edition_id is not None else IsbnRequest.Status.REVIEW,
            rejection_reason="",
        )
        # Append the lookup attempts to the request's history. This is done in bulk for efficiency.
        IsbnRequestAttempt.objects.bulk_create(
            IsbnRequestAttempt(
                request_id=request_id,
                source=attempt.source,
                checked_at=attempt.checked_at,
                outcome=attempt.outcome,
                http_status=attempt.http_status,
                detail=attempt.detail,
            )
            for attempt in attempts
        )
        return edition_id
