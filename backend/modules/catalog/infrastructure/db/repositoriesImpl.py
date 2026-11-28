from ...core.domain.author import AuthorId
from ...core.domain.edition import Edition, EditionId
from ...models import Edition as EditionModel


class DjangoEditionRepository:
    def list_editions(self) -> list[Edition]:
        rows = EditionModel.objects.order_by("pk").prefetch_related("authors")
        return [self._to_domain(row) for row in rows]

    def get_edition(self, edition_id: EditionId) -> Edition | None:
        row = EditionModel.objects.prefetch_related("authors").filter(pk=edition_id).first()
        return self._to_domain(row) if row is not None else None

    @staticmethod
    def _to_domain(row: EditionModel) -> Edition:
        return Edition(
            edition_id=EditionId(row.pk),
            title=row.title,
            isbn=row.isbn,
            publication_year=row.publication_year,
            author_ids=tuple(AuthorId(author.pk) for author in row.authors.all()),
        )
