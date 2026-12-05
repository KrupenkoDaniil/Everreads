from enum import StrEnum
from unicodedata import normalize


_RUSSIAN_ALPHABET = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
_TITLE_COLLATION = str.maketrans(_RUSSIAN_ALPHABET, "".join(sorted(_RUSSIAN_ALPHABET)))


def title_sort_key(title: str) -> str:
    return normalize("NFC", title.casefold()).translate(_TITLE_COLLATION)


class CatalogSort(StrEnum):
    TITLE_ASC = "titleAsc"
    TITLE_DESC = "titleDesc"
    YEAR_ASC = "yearAsc"
    YEAR_DESC = "yearDesc"
