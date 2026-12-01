import json
from datetime import UTC, datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ...core.domain.isbn import normalize_isbn
from ...core.domain.isbn_request import LookupAttempt, LookupOutcome


def google_books_url(isbn: str) -> str:
    return "https://books.google.com/books?" + urlencode({"q": f"isbn:{isbn}"})


def _get_volume_results(isbn: str, api_key: str) -> list:
    query = urlencode({"q": f"isbn:{isbn}", "key": api_key, "maxResults": "10"})
    request = Request(f"https://www.googleapis.com/books/v1/volumes?{query}", headers={"Accept": "application/json"})
    with urlopen(request, timeout=5) as response:
        items = json.load(response).get("items", [])
    if not isinstance(items, list):
        raise ValueError("Invalid API response")
    return items


def _matches_isbn(value: object, isbn: str) -> bool:
    try:
        return isinstance(value, str) and normalize_isbn(value) == isbn
    except ValueError:
        return False


class GoogleBooksLookup:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def __call__(self, isbn: str) -> LookupAttempt:
        source = "Google Books"
        checked_at = datetime.now(UTC)
        if not self.api_key:
            return LookupAttempt(source, checked_at, LookupOutcome.UNAVAILABLE, "Ключ Google Books не настроен.")
        try:
            for item in _get_volume_results(isbn, self.api_key):
                numbers = item.get("volumeInfo", {}).get("industryIdentifiers", [])
                if any(_matches_isbn(number.get("identifier"), isbn) for number in numbers):
                    return LookupAttempt(source, checked_at, LookupOutcome.PREVIEW, "Издание доступно для просмотра.", 200)
        except HTTPError as error:
            return LookupAttempt(source, checked_at, LookupOutcome.UNAVAILABLE, f"Сервис вернул HTTP {error.code}.", error.code)
        except (URLError, TimeoutError, ValueError, TypeError, AttributeError):
            return LookupAttempt(source, checked_at, LookupOutcome.UNAVAILABLE, "Сервис недоступен или вернул неверный ответ.")
        return LookupAttempt(source, checked_at, LookupOutcome.NOT_FOUND, "Издание по ISBN не найдено.", 200)
