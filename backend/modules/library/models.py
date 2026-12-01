from django.conf import settings
from django.db import models


class LibraryEntry(models.Model):
    account = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    edition = models.ForeignKey("catalog.Edition", on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("account", "edition"), name="library_account_edition_unique"),
        ]
