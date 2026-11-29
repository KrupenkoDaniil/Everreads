from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class Account(AbstractUser):
    email = models.EmailField(verbose_name="email")
    REQUIRED_FIELDS = ["email"]

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_account_email_unique"),
            models.CheckConstraint(condition=~models.Q(email=""), name="accounts_account_email_present"),
        ]
