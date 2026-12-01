from django import template
from django.db import DatabaseError

from modules.accounts.core.domain.account import AccountId

from ..infrastructure.db.basket_impl import DjangoBasketRepository


register = template.Library()


@register.simple_tag(takes_context=True)
def basket_item_count(context: template.Context) -> int | None:
    user = context.get("user")
    if user is None or not user.is_authenticated:
        return 0
    try:
        return DjangoBasketRepository().count(AccountId(user.pk))
    except DatabaseError:
        return None
