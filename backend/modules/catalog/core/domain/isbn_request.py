from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class LookupOutcome(StrEnum):
    NOT_FOUND = "not_found"
    UNAVAILABLE = "unavailable"
    PREVIEW = "preview"


@dataclass(frozen=True)
class LookupAttempt:
    source: str
    checked_at: datetime
    outcome: LookupOutcome
    detail: str
    http_status: int | None = None
