# Everreads
Студент группы Н255Б Крупенко Даниил Геннадьевич

Everreads — веб-сервис для поиска электронных изданий и ведения личной библиотеки. Читатели могут сохранять книги в список «Хочу почитать», добавлять их в корзину и подавать заявки на добавление отсутствующих изданий по ISBN. Проект реализован как модульный монолит на Python и Django 5.2 с базой данных SQLite.

**Тестовый аккаунт:**
login: test
password: 7Sk-2uP-LyG-u35

Ссылка на [сайт](https://everreads.krupenko.ru/catalog/)

## Запуск через Docker

Для локального запуска по HTTP используется конфигурация `config.preview`. При старте контейнера применяются миграции, а SQLite хранится в именованном томе `everreads-preview-data`.

### Linux (bash/zsh)

Требуется установленный и запущенный Docker Engine или Docker Desktop. Перед сборкой доступ к Docker проверяется командой `docker info`. Если Docker Engine установлен как системная служба systemd и остановлен, запуск выполняется следующими командами:

Запуск docker сервиса

```bash
sudo systemctl start docker
docker info
```

Сборка контейнера

```bash
sudo docker build -t everreads-preview .
```

После успешной сборки контейнер запускается следующей командой:

```bash
sudo docker run -d --name everreads-preview \
  -p 127.0.0.1:18767:8000 \
  -v everreads-preview-data:/data \
  -e DJANGO_SETTINGS_MODULE=config.preview \
  everreads-preview sh -ec 'python manage.py migrate --noinput && exec python manage.py runserver 0.0.0.0:8000 --noreload'
```

### Windows (PowerShell)

Команды выполняются в PowerShell из корня проекта после запуска Docker Desktop в режиме Linux-контейнеров. [Установка Docker Desktop для Windows](https://docs.docker.com/desktop/setup/install/windows-install/)

```powershell
docker build -t everreads-preview .
docker run -d --name everreads-preview `
  -p 127.0.0.1:18767:8000 `
  -v everreads-preview-data:/data `
  -e DJANGO_SETTINGS_MODULE=config.preview `
  everreads-preview sh -ec 'python manage.py migrate --noinput && exec python manage.py runserver 0.0.0.0:8000 --noreload'
```

### Работа с контейнером (Linux и Windows)

После запуска доступны [каталог](http://127.0.0.1:18767/catalog/) и [панель администрирования](http://127.0.0.1:18767/admin/). Журнал запуска доступен через `docker logs everreads-preview`.

Для загрузки демоданных в пустую базу и создания администратора используются команды внутри контейнера.

```text
docker exec everreads-preview python manage.py loaddata catalog_demo
docker exec -it everreads-preview python manage.py createsuperuser
```

Для подключения Google Books или SMTP используется `.env`, описанный ниже. Параметр `--env-file .env` добавляется в `docker run` перед именем образа. Если SMTP не используется, `DJANGO_SMTP_HOST` оставляется пустым, а письма доступны в журнале контейнера.

Для остановки используется `docker stop everreads-preview`, для повторного запуска — `docker start everreads-preview`. База данных хранится в томе между запусками.

## Локальный запуск

Для запуска требуются Python 3.12 или новее и `uv`. Первый блок команд выполняется из корня проекта, остальные — из `backend/`. [Установка uv](https://docs.astral.sh/uv/getting-started/installation/)

### 1. Установка зависимостей

```text
cd backend
uv sync --locked
```

### 2. Применение миграций

Перед миграцией существующей базы требуется резервная копия `backend/db.sqlite3`. При первом применении миграций база создаётся автоматически.

```text
uv run --locked python manage.py showmigrations --plan
uv run --locked python manage.py migrate
```

После изменения моделей миграции создаются командой `uv run --locked python manage.py makemigrations` и применяются командой `migrate`.

### 3. Загрузка демоданных

В пустую локальную базу можно загрузить 30 демонстрационных изданий. Они используются в примерах проверки каталога.

```text
uv run --locked python manage.py loaddata catalog_demo
```

### 4. Создание администратора

Для проверки панели администрирования требуется учётная запись администратора. Команда запрашивает логин, email и пароль.

```text
uv run --locked python manage.py createsuperuser
```

### 5. Запуск сервера

```text
uv run --locked python manage.py runserver
```

Локальные точки входа — [каталог](http://127.0.0.1:8000/catalog/) и [панель администрирования](http://127.0.0.1:8000/admin/). Если порт `8000` занят, адрес можно передать аргументом `runserver`, например `127.0.0.1:8767`. В ссылках на локальный сайт тогда используется выбранный порт.

### Google Books и почта через `.env`

Файл `.env` создаётся в корне проекта на основе [`.env.example`](.env.example). Git игнорирует файл `.env`.

- **Google Books.** В проекте Google Cloud включается Books API и создаётся ключ с доступом к нему. Ключ указывается в `GOOGLE_BOOKS_API_KEY`. [Books API в Google Cloud](https://console.cloud.google.com/apis/library/books.googleapis.com) · [Создание ключа](https://docs.cloud.google.com/docs/authentication/api-keys#create)
- **Почта Mail.ru.** В `DJANGO_SMTP_USER` и `DJANGO_FROM_EMAIL` указывается адрес ящика, в `DJANGO_SMTP_PASSWORD` — пароль для внешнего приложения. Для подключения используются `DJANGO_SMTP_HOST=smtp.mail.ru` и `DJANGO_SMTP_PORT=465`. Для вывода писем в терминале нужно удалить `smtp.mail.ru`. [Настройка почты Mail.ru](https://help.mail.ru/mail/login/mailer/)

Запуск из `backend/` с настройками из `.env` выполняется следующей командой.

```text
uv run --locked --env-file ../.env python manage.py runserver
```

При локальном запуске без SMTP письма со ссылками подтверждения и сброса пароля выводятся в терминал сервера. При настроенном SMTP проверка доставки выполняется через доступный тестовый почтовый ящик. Без ключа Google Books заявку по ISBN можно подать, а в истории запроса будет указано, что ключ не настроен.

## Проверка функций

### Автоматические проверки

Команды выполняются из `backend/`. Django запускает тесты в отдельной базе, а запросы к внешним сервисам в тестах подменяются.

```text
uv run --locked python manage.py check
uv run --locked python manage.py makemigrations --check --dry-run
uv run --locked python manage.py test
```

## Устройство проекта

Каталог, аккаунты, библиотека и корзина работают в одном проекте Django и используют общую базу SQLite. Код каждого модуля хранится в своей папке.

| Расположение                               | Назначение                                                                                                                     |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------ |
| `backend/`                                 | Код сервера, `manage.py` и файлы зависимостей Python.                                                                          |
| `backend/config/`                          | Настройки Django, корневые маршруты и `wiring.py`, где сервисы получают свои адаптеры.                                         |
| `backend/modules/<модуль>/core/`           | Правила предметной области в `domain/`, операции приложения в `services/`, интерфейсы хранилища и внешних сервисов в `ports/`. |
| `backend/modules/<модуль>/infrastructure/` | Обработчики HTTP в `controllers/` и работа с базой через Django ORM в `db/`.                                                   |
| `backend/modules/<модуль>/`                | `models.py` описывает таблицы, `migrations/` хранит историю схемы, `tests/` — тесты модуля.                                    |
| `templates/` и `static/`                   | Django-шаблоны страниц, CSS, JavaScript и изображения.                                                                         |

При открытии `/catalog/` Django вызывает `CatalogView`. Представление передаёт фильтры в `CatalogService`, сервис читает издания через адаптер Django ORM, а представление формирует HTML из `templates/catalog/index.html`.

### Архитектурные документы

- Требования и пользовательские сценарии. [PRD](arcitecture/PRD.md) · [Сценарии](arcitecture/scenarios/)
- Компоненты системы и схема базы. [C4](arcitecture/C4.md) · [ERD](arcitecture/ERD.md)
- Решения по стеку и устройству приложения. [ADR](arcitecture/ADR.md)
