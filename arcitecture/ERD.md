# ERD Everreads · MVP

Логическая схема общей БД SQLite для MVP. `PK` — первичный ключ, `FK` — внешний ключ, `UK` — ограничение уникальности, `?` — поле допускает `NULL`. `ACCOUNT` и `EDITION` на всех схемах обозначают одни и те же таблицы. [ADR](ADR.md) · [Сценарии MVP](Scenarios/MVP/)

## Аккаунты и каталог

```mermaid
erDiagram
    ACCOUNT ||..o{ ISBN_REQUEST : submits
    EDITION o|..o{ ISBN_REQUEST : resolves
    ISBN_REQUEST ||--o{ ISBN_ATTEMPT : records
    EDITION ||--o{ EDITION_AUTHOR : has
    AUTHOR ||--o{ EDITION_AUTHOR : credited_in
    EDITION ||--o{ EDITION_GENRE : has
    GENRE ||--o{ EDITION_GENRE : classifies

    ACCOUNT {
        id id PK
        text login UK
        text email UK
        text password_hash
        text role
    }
    REGISTRATION {
        id id PK
        text login
        text email
        text password_hash
        text state
        datetime expires_at
    }
    EDITION {
        id id PK
        text title
        text isbn UK
        text publisher "?"
        int publication_year "?"
        text language "?"
        int page_count "?"
        text synopsis "?"
        text cover_ref "?"
    }
    AUTHOR {
        id id PK
        text name
    }
    GENRE {
        id id PK
        text name UK
    }
    EDITION_AUTHOR {
        id edition_id PK, FK
        id author_id PK, FK
    }
    EDITION_GENRE {
        id edition_id PK, FK
        id genre_id PK, FK
    }
    ISBN_REQUEST {
        id id PK
        id requester_id FK
        id edition_id FK "?"
        text isbn
        text state
        datetime submitted_at
        text rejection_reason "?"
    }
    ISBN_ATTEMPT {
        id request_id PK, FK
        int attempt_no PK
        text api_source
        datetime attempted_at
        text outcome
        text response_code "?"
        text failure_detail "?"
    }
```

- Действующая заявка резервирует логин. При подтверждении аккаунт создаётся и заявка завершается одной транзакцией. Email аккаунта уникален для входа и восстановления. Сессии и ссылки подтверждения и сброса обслуживает инфраструктура аутентификации.
- У издания ISBN обязательный и уникальный. Запрос хранит ISBN, ссылку на издание при добавлении или причину отказа при отклонении. Результат и причина для уведомления берутся из запроса.
- `EDITION_AUTHOR` связывает `EDITION.id` и `AUTHOR.id`. Каждая строка хранит одну пару издания и автора.

## Личная библиотека

```mermaid
erDiagram
    ACCOUNT ||..o| LIBRARY : owns
    LIBRARY ||..o{ LIBRARY_ENTRY : contains
    LIBRARY ||..o{ MANUAL_BOOK : owns
    EDITION o|..o{ LIBRARY_ENTRY : source
    MANUAL_BOOK o|..|| LIBRARY_ENTRY : source
    LIBRARY ||--o{ LIBRARY_COMMAND_RESULT : records

    LIBRARY {
        id id PK
        id owner_id FK, UK
        int version
    }
    LIBRARY_ENTRY {
        id id PK
        id library_id FK
        id edition_id FK "?"
        id manual_book_id FK, UK "?"
        text reading_status
        date last_read_on "?"
        int reread_count
        int priority
        decimal rating "?"
        datetime added_at
        datetime updated_at
    }
    MANUAL_BOOK {
        id id PK
        id library_id FK
        text title
        text[] authors
        text[] genres
        text publisher "?"
        int publication_year "?"
        text language "?"
        int page_count "?"
        text synopsis "?"
        text cover_ref "?"
    }
    LIBRARY_COMMAND_RESULT {
        id library_id PK, FK
        text command_key PK
        text command_fingerprint
        json result
        datetime expires_at
    }
```

| Ограничение | Реализация |
|---|---|
| Источник записи | Заполнен ровно один из `edition_id` и `manual_book_id`. Пара `library_id + edition_id` уникальна для каталожных записей. |
| Ручная книга | Принадлежит той же библиотеке, что и её единственная личная запись. Создание, правка и удаление связанных данных выполняются транзакционно. Дубли проверяются в пределах библиотеки по названию, авторам и числу страниц по S‑04 и S‑05. |
| Очередь чтения | Позиции 1…N уникальны в пределах библиотеки только в статусе «Хочу прочитать». |
| Оценка и рейтинг | Личная оценка от 0,5 до 5 с шагом 0,5. Среднее и число оценок вычисляются из `LIBRARY_ENTRY` по `edition_id` с учётом сохранённых оценок при любом статусе. |
| Повтор команды | Техническая запись хранит результат для повторов по S‑03 и S‑04. Окно хранения требует уточнения. |

## Списки, подборки и корзина

```mermaid
erDiagram
    ACCOUNT ||..o{ BOOK_LIST : owns
    ACCOUNT ||..o{ COLLECTION : owns
    ACCOUNT ||--o{ CART_ITEM : holds
    EDITION ||--o{ CART_ITEM : added_to
    BOOK_LIST ||--|{ LIST_ITEM : contains
    EDITION ||--o{ LIST_ITEM : listed_in
    COLLECTION ||..o{ COLLECTION_ITEM : contains
    EDITION o|..o{ COLLECTION_ITEM : appears_in
    BOOK_LIST o|..o{ COLLECTION_ITEM : included_in

    BOOK_LIST {
        id id PK
        id owner_id FK
        text title
    }
    LIST_ITEM {
        id list_id PK, FK
        id edition_id PK, FK
        int position
    }
    COLLECTION {
        id id PK
        id owner_id FK
        text title
        text description "?"
        text cover_ref "?"
    }
    COLLECTION_ITEM {
        id id PK
        id collection_id FK
        id edition_id FK "?"
        id list_id FK "?"
        int position
    }
    CART_ITEM {
        id account_id PK, FK
        id edition_id PK, FK
    }
```

- Название уникально в пределах владельца отдельно для списков и подборок. Сравнение игнорирует регистр и пробелы по краям. Позиции уникальны внутри своего списка или подборки.
- У элемента подборки заполнен ровно один из `edition_id` и `list_id`. Каждая прямая ссылка встречается один раз. Включённый список принадлежит владельцу подборки.
- Удаление списка удаляет его позиции и включения в подборки. Удаление подборки удаляет её собственные элементы. Пустая корзина определяется отсутствием позиций аккаунта.
