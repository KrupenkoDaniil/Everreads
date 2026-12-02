# Everreads

Everreads — веб-сервис для поиска электронных изданий и ведения личной библиотеки. Читатели могут сохранять книги в список «Хочу почитать», добавлять их в корзину и подавать заявки на добавление отсутствующих изданий по ISBN. Проект реализован как модульный монолит на Python и Django 5.2 с базой данных SQLite.

## Локальный запуск

### 1. Установка зависимостей

```text
cd backend
uv sync --locked
```

### 2. Примени миграции

Перед миграцией существующей базы нужно сохранить копию `backend/db.sqlite3`.

```text
uv run --locked python manage.py showmigrations --plan
uv run --locked python manage.py migrate
```

После изменения моделей сначала нужно сделать миграцию командой `uv run --locked python manage.py makemigrations`, затем примените её командой `migrate` выше.

### 3. Загрузка демоданных

Для свежей локальной базы после миграций.

```text
uv run --locked python manage.py loaddata catalog_demo
```

### 4. Создание администратора для входа в админку

Команда запросит логин, email и пароль.

```text
uv run --locked python manage.py createsuperuser
```

### 5. Запусти сервер

```text
cd backend
uv run --locked python manage.py runserver
```

## Запуск на homeserver

Docker Compose собирает образ из `Dockerfile`. При запуске контейнер собирает статику, применяет миграции и запускает Django через Gunicorn. SQLite хранится в томе `everreads_sqlite`, который сохраняется при пересоздании контейнера. Контейнер использует настройки `config.production` и доступен Caddy на `127.0.0.1:18767`.

Скопируй файлы проекта на сервер или обнови серверную копию до версии с `compose.yaml`. В корне `~/Everreads` при первом запуске создай `.env`.

```bash
cd ~/Everreads
test -e .env || install -m 600 .env.example .env
python -c 'import secrets; print(secrets.token_urlsafe(64))'
```

Сохрани сгенерированное значение в `DJANGO_SECRET_KEY` и сохрани этот ключ при последующих обновлениях. Без `DJANGO_SMTP_HOST` подтверждение регистрации и восстановление пароля временно недоступны. Чтобы включить отправку писем, заполни `DJANGO_SMTP_HOST`, `DJANGO_SMTP_PORT` и `DJANGO_FROM_EMAIL` по данным почтового провайдера и пересоздай контейнер командой `sudo docker compose up -d --wait`. Если провайдер требует авторизацию, заполни `DJANGO_SMTP_USER` и `DJANGO_SMTP_PASSWORD`. Порт `465` включает SMTP через TLS, для порта `587` используется STARTTLS. Если в пароле есть `$`, укажи значение в одинарных кавычках. `GOOGLE_BOOKS_API_KEY` используется при проверке ISBN.

```bash
sudo docker compose up -d --build --wait
sudo docker compose exec web python manage.py check --deploy
curl -fsS -o /dev/null -w '%{http_code}\n' \
  -H 'Host: everreads.krupenko.ru' -H 'X-Forwarded-Proto: https' \
  http://127.0.0.1:18767/catalog/
```

Ожидаемый ответ каталога — `200`. База первого запуска пуста. Демоиздания можно загрузить в пустую базу командой `sudo docker compose exec web python manage.py loaddata catalog_demo`. Для создания администратора выполни `sudo docker compose exec web python manage.py createsuperuser`. Перед обновлением с миграциями сделай резервную копию SQLite. Команда `docker compose down -v` удаляет том с базой.

`check --deploy` выдаёт предупреждения `W005` и `W021` о настройках HSTS. Текущая политика HSTS действует для `everreads.krupenko.ru` в течение суток.

### DNS и Caddy

В зоне `krupenko.ru` в Selectel добавь запись типа `A` с именем `everreads`, значением `195.191.147.35` и TTL `3600`. Этот адрес ведёт на действующий входной Caddy. [Добавление записи в Selectel](https://docs.selectel.ru/dns-hosting/records/add-record/)

На сервере выполни `sudoedit /etc/caddy/Caddyfile` и добавь блок.

```caddyfile
everreads.krupenko.ru {
    redir / /catalog/ 302
    reverse_proxy 127.0.0.1:18767
}
```

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

После появления DNS-записи Caddy получит сертификат для поддомена. Проверь [Everreads](https://everreads.krupenko.ru/) через внешнюю сеть. Корневой адрес должен открыть каталог. Для проверки почты выполни регистрацию с доступным почтовым ящиком и открой ссылку из письма. [Автоматический HTTPS в Caddy](https://caddyserver.com/docs/automatic-https)

## Устройство проекта

Каталог, аккаунты, библиотека и корзина работают в одном приложении Django и используют одну SQLite. Код каждого модуля хранится в своей папке.

| Где | Что искать |
| --- | --- |
| `backend/` | Код сервера, `manage.py` и файлы зависимостей Python. |
| `backend/config/` | Настройки Django, корневые маршруты и `wiring.py`, где сервисы получают свои адаптеры. |
| `backend/modules/<модуль>/core/` | Правила предметной области в `domain/`, операции приложения в `services/`, интерфейсы хранилища и внешних сервисов в `ports/`. |
| `backend/modules/<модуль>/infrastructure/` | Обработчики HTTP в `controllers/` и работа с базой через Django ORM в `db/`. |
| `backend/modules/<модуль>/` | `models.py` описывает таблицы, `migrations/` хранит историю схемы, `tests/` — тесты модуля. |
| `templates/` и `static/` | Django-шаблоны страниц, CSS, JavaScript и изображения. |

При открытии `/catalog/` Django вызывает `CatalogView`. Представление передаёт фильтры в `CatalogService`, сервис читает издания через адаптер Django ORM, а представление формирует HTML из `templates/catalog/index.html`.

### Архитектурные документы

- Требования и пользовательские сценарии. [PRD](arcitecture/PRD.md) · [Сценарии](arcitecture/scenarios/)
- Компоненты системы и схема базы. [C4](arcitecture/C4.md) · [ERD](arcitecture/ERD.md)
- Решения по стеку и устройству приложения. [ADR](arcitecture/ADR.md)
