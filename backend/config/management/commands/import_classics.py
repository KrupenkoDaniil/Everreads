import json
from collections import Counter
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import URLValidator
from django.db import transaction

from modules.catalog.core.domain.isbn import normalize_isbn
from modules.catalog.core.ports.isbn_repo import EditionImportData, EditionImportResult
from modules.catalog.infrastructure.db.isbn_impl import DjangoIsbnEditionRepository


class Command(BaseCommand):
    help = "Загружает подборку из 20 произведений русской классики XIX века."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Проверить метаданные и ссылки без записи в базу.")

    def handle(self, *args, **options):
        manifest_path = settings.BASE_DIR / "modules" / "catalog" / "data" / "classics_20.json"
        editions = self._load_editions(manifest_path)
        if options["dry_run"]:
            self.stdout.write(f"Проверено изданий и ссылок на обложки: {len(editions)}. База данных не изменена.")
            return

        repository = DjangoIsbnEditionRepository()
        with transaction.atomic():
            results = Counter(repository.import_edition(edition) for edition in editions)
        self.stdout.write(self.style.SUCCESS(
            f"Добавлено изданий: {results[EditionImportResult.CREATED]}. "
            f"Добавлено обложек к существующим изданиям: {results[EditionImportResult.COVER_ADDED]}. "
            f"Пропущено существующих изданий: {results[EditionImportResult.EXISTING]}."
        ))

    def _load_editions(self, manifest_path: Path) -> list[EditionImportData]:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise CommandError(f"Не удалось прочитать {manifest_path}: {error}") from error
        rows = manifest.get("editions") if isinstance(manifest, dict) else None
        if not isinstance(rows, list) or len(rows) != 20:
            raise CommandError("Список должен содержать 20 изданий.")

        editions = []
        isbn_numbers = set()
        for index, row in enumerate(rows, start=1):
            try:
                edition = self._parse_edition(row)
                if edition.isbn in isbn_numbers:
                    raise ValueError(f"ISBN {edition.isbn} уже встречался в списке.")
            except ValueError as error:
                raise CommandError(f"Запись {index}: {error}") from error
            editions.append(edition)
            isbn_numbers.add(edition.isbn)
        return editions

    @staticmethod
    def _parse_edition(row: object) -> EditionImportData:
        if not isinstance(row, dict):
            raise ValueError("Ожидается объект с метаданными издания.")

        def read_text(key: str) -> str:
            value = row.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Требуется непустое поле {key}.")
            return value.strip()

        def read_names(key: str) -> tuple[str, ...]:
            values = row.get(key)
            if not isinstance(values, list) or not values or any(
                not isinstance(value, str) or not value.strip() for value in values
            ):
                raise ValueError(f"Требуется непустой список {key}.")
            return tuple(dict.fromkeys(value.strip() for value in values))

        def read_optional_number(key: str) -> int | None:
            value = row.get(key)
            if value is not None and (type(value) is not int or value <= 0):
                raise ValueError(f"Поле {key} должно быть положительным целым числом или null.")
            return value

        cover_url = read_text("cover_url")
        try:
            URLValidator(schemes=("https",))(cover_url)
        except ValidationError as error:
            raise ValueError("Требуется действительная HTTPS-ссылка на обложку.") from error

        return EditionImportData(
            isbn=normalize_isbn(read_text("isbn")),
            title=read_text("title"),
            authors=read_names("authors"),
            genres=read_names("genres"),
            publisher=read_text("publisher"),
            language=read_text("language"),
            publication_year=read_optional_number("publication_year"),
            page_count=read_optional_number("page_count"),
            annotation=read_text("annotation"),
            cover_url=cover_url,
        )
