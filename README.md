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
