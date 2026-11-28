from django.db import models

# Define ORM models for the catalog application in a Django project. These models represent the structure of the database tables and their relationships.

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
