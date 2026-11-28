"""
ASGI config for config project.

It exposes the ASGI callable as a module-level variable named ``application``.

It is needed for asynchronous web servers to process requests and forward them to web applications or frameworks written in Python.
While an async view awaits data, the server can work on another request.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_asgi_application()
