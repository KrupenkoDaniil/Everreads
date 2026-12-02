from string import whitespace

from django.db import models
from django.db.models.lookups import Exact

# Define ORM models for the catalog application in a Django project. These models represent the structure of the database tables and their relationships.

# Keep database checks aligned with the domain's str.strip() validation.
_EDITION_WHITESPACE = (
    whitespace + "\x1c\x1d\x1e\x1f\x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005"
    "\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"
)


def _has_non_blank_text(field: str):
    trimmed = models.Func(
        models.F(field),
        models.Value(_EDITION_WHITESPACE),
        function="LTRIM",
        output_field=models.TextField(),
    )
    return ~Exact(trimmed, models.Value(""))


class _ByNameManager(models.Manager):
    def get_by_natural_key(self, name: str):
        return self.filter(name=name).earliest("pk")


class _ByIsbnManager(models.Manager):
    def get_by_natural_key(self, isbn: str):
        return self.get(isbn=isbn)


class Author(models.Model):
    name = models.TextField()
    objects = _ByNameManager()

    def __str__(self) -> str:
        return self.name

    def natural_key(self) -> tuple[str]:
        return (self.name,)


class Genre(models.Model):
    name = models.TextField(unique=True)
    objects = _ByNameManager()

    def __str__(self) -> str:
        return self.name

    def natural_key(self) -> tuple[str]:
        return (self.name,)


class Edition(models.Model):
    title = models.TextField()
    isbn = models.TextField(unique=True)
    publisher = models.TextField(blank=True, default="")
    language = models.TextField(blank=True, default="")
    publication_year = models.IntegerField(null=True, blank=True)
    page_count = models.PositiveIntegerField(null=True, blank=True)
    annotation = models.TextField(blank=True, default="")
    cover_path = models.TextField(blank=True, default="")
    authors = models.ManyToManyField(Author, blank=True)
    genres = models.ManyToManyField(Genre, blank=True)
    objects = _ByIsbnManager()

    def natural_key(self) -> tuple[str]:
        return (self.isbn,)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=_has_non_blank_text("title"), name="catalog_edition_title_not_blank"),
            models.CheckConstraint(condition=_has_non_blank_text("isbn"), name="catalog_edition_isbn_not_blank"),
        ]


class IsbnRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Принят"
        REVIEW = "review", "Передан администратору"
        ADDED = "added", "Добавлено"
        REJECTED = "rejected", "Отклонён"

    isbn = models.CharField(max_length=13)
    requester_id = models.PositiveBigIntegerField()
    submitted_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=12, choices=Status, default=Status.PENDING)
    edition = models.ForeignKey(Edition, on_delete=models.SET_NULL, null=True, blank=True)
    rejection_reason = models.TextField(blank=True)


class IsbnRequestAttempt(models.Model):
    request = models.ForeignKey(IsbnRequest, on_delete=models.CASCADE, related_name="attempts")
    source = models.CharField(max_length=32)
    checked_at = models.DateTimeField()
    outcome = models.CharField(max_length=16)
    http_status = models.PositiveSmallIntegerField(null=True, blank=True)
    detail = models.TextField()
