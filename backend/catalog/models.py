from django.db import models


class Author(models.Model):
    name = models.TextField()


class Edition(models.Model):
    title = models.TextField()
    isbn = models.TextField(unique=True)
    publication_year = models.IntegerField(null=True, blank=True)
    authors = models.ManyToManyField(Author, blank=True)
