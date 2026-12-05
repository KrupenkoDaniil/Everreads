from django.apps import AppConfig
from django.db.backends.signals import connection_created


class CatalogConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'modules.catalog'
    label = 'catalog'

    
    def ready(self) -> None:
        from .infrastructure.db.catalog_impl import register_catalog_functions

        connection_created.connect(register_catalog_functions)
