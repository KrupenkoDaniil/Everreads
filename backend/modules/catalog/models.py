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


class Author(models.Model):
    name = models.TextField()


class Genre(models.Model):
    name = models.TextField(unique=True)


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

    class Meta:
        constraints = [
            models.CheckConstraint(condition=_has_non_blank_text("title"), name="catalog_edition_title_not_blank"),
            models.CheckConstraint(condition=_has_non_blank_text("isbn"), name="catalog_edition_isbn_not_blank"),
        ]
