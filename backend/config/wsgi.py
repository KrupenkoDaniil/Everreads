"""
Web Server Gateway Interface (WSGI) config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

It is needed for synchronous web servers to forward requests to web applications or frameworks written in Python.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()
