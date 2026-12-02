from .settings import *
from .settings import DATABASES as LOCAL_DATABASES

ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
DATABASES = {"default": {**LOCAL_DATABASES["default"], "NAME": "/data/db.sqlite3"}}
