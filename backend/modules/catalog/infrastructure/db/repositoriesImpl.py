from ...core.domain.author import AuthorId
from ...core.domain.edition import Edition, EditionId
from ...models import Edition as EditionModel


class DjangoEditionRepository:
    def list_editions(self) -> list[Edition]:
        rows = EditionModel.objects.order_by("pk").prefetch_related("authors")
        return [
            Edition(
                edition_id=EditionId(row.pk),
                title=row.title,
                isbn=row.isbn,
                publication_year=row.publication_year,
                author_ids=tuple(AuthorId(author.pk) for author in row.authors.all()),
            )
            for row in rows
        ]
