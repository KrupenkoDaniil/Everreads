FROM ghcr.io/astral-sh/uv:0.13.5 AS uv
FROM python:3.13-slim

COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN groupadd --gid 10001 everreads \
    && useradd --uid 10001 --gid everreads --no-create-home everreads \
    && install -d -o everreads -g everreads /app/staticfiles /data

WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --python /usr/local/bin/python

COPY backend/manage.py ./
COPY backend/config/ ./config/
COPY backend/modules/ ./modules/
COPY static/ /app/static/
COPY templates/ /app/templates/

ENV DJANGO_SETTINGS_MODULE=config.production
USER everreads
EXPOSE 8000

CMD ["/bin/sh", "-ec", "python manage.py collectstatic --noinput \
    && python manage.py migrate --noinput \
    && exec gunicorn --bind 0.0.0.0:8000 --workers 1 --access-logfile - config.wsgi:application"]
