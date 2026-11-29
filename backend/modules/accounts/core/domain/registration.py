from dataclasses import dataclass
from datetime import datetime, timedelta


REGISTRATION_LIFETIME = timedelta(hours=24)


@dataclass(frozen=True)
class Registration:
    username: str
    email: str
    password_hash: str
    token_digest: str
    expires_at: datetime

    # Returns a new Registration instance with the provided details and an expiration time set to now + REGISTRATION_LIFETIME.
    @classmethod
    def submit(cls, username: str, email: str, password_hash: str, token_digest: str, now: datetime) -> "Registration":
        return cls(username, email, password_hash, token_digest, now + REGISTRATION_LIFETIME)

    def can_confirm(self, now: datetime) -> bool:
        return now < self.expires_at
