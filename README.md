# kaiten-mcp

Русский | [English](README.en.md)

<!-- mcp-name: io.github.evvfebruary/kaiten-mcp -->

**MCP-сервер для [Kaiten](https://kaiten.ru/)** — интеграция канбан-досок и задач Kaiten с AI-ассистентами ([Cursor](https://cursor.com/), [Claude Code](https://docs.anthropic.com/en/docs/claude-code) и любым MCP-клиентом).

Управляйте карточками прямо из чата: создавайте задачи, перемещайте по колонкам, обновляйте описания, оставляйте комментарии и теги — без ручного копирования из веб-интерфейса и без огромных JSON-ответов API в контексте модели.

## Зачем это нужно

- Подключить **Kaiten к Cursor / Claude Code** через [Model Context Protocol](https://modelcontextprotocol.io/)
- Работать с пространствами, досками, колонками и карточками голосом агента
- Экономить токены: ответы компактные по умолчанию (описания — только по запросу)
- Развернуть локально (stdio) или для команды (Streamable HTTP / Docker / Kubernetes)

## Возможности

- Локальный транспорт **stdio** для Cursor и Claude Code
- Удалённый **Streamable HTTP** (`POST /mcp`) для командного хостинга
- Токен Kaiten на каждый запрос (credentials не сохраняются на диске)
- Компактные списки: страница по умолчанию 20 (макс. 100), без вложений и «шумных» вложенных полей
- Бенчмарки размера payload (`kaiten-mcp-benchmark`), чтобы ответы не раздувались со временем
- Структурированные логи в stderr (безопасно для stdio MCP)

## Быстрый старт

### Требования

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- API-токен Kaiten (Профиль → API-ключ в вашем инстансе, например `https://<компания>.kaiten.ru/profile/api-key`)

### 1. Установка и запуск

```bash
export KAITEN_API_TOKEN='ваш-токен'
export KAITEN_WORKSPACE_SLUG='ваша-компания'   # → https://ваша-компания.kaiten.ru/api/v1

uvx kaiten-mcp --transport stdio
```

`uvx` скачивает пакет из PyPI, создаёт изолированное окружение и запускает сервер.
Клонировать репозиторий не требуется.

Для on-prem / кастомного домена вместо slug задайте полный корень API:

```bash
export KAITEN_BASE_URL='https://kaiten.example.com/api/v1'
```

Остальные переменные — в [`.env.example`](.env.example).

### 2. Cursor

Для разработки в этом репозитории конфиг уже есть: [`.cursor/mcp.json`](.cursor/mcp.json).
Для использования в другом проекте добавьте сервер в его `.cursor/mcp.json`, сохранив существующие записи:

```json
{
  "mcpServers": {
    "kaiten": {
      "command": "uvx",
      "args": ["kaiten-mcp", "--transport", "stdio"],
      "env": {
        "KAITEN_API_TOKEN": "${env:KAITEN_API_TOKEN}",
        "KAITEN_WORKSPACE_SLUG": "${env:KAITEN_WORKSPACE_SLUG}"
      }
    }
  }
}
```

Этот вариант устанавливает пакет из PyPI и не требует клонирования репозитория.
`uvx` должен быть доступен в PATH процесса Cursor.
Для on-prem замените запись workspace slug на `"KAITEN_BASE_URL": "${env:KAITEN_BASE_URL}"`
и экспортируйте полный корень API.

1. Экспортируйте токен и workspace в окружение, которое наследует Cursor:

```bash
export KAITEN_API_TOKEN='ваш-токен'
export KAITEN_WORKSPACE_SLUG='ваша-компания'
```

2. Перезапустите Cursor после смены переменных окружения.
3. Откройте **Output → MCP Logs** и убедитесь, что сервер `kaiten` подключился.
4. Попросите агента: «покажи пространства» или «найди задачи на доске …».

`${env:KAITEN_API_TOKEN}` и `${env:KAITEN_WORKSPACE_SLUG}` подставляет Cursor. Не коммитьте реальные токены.

### 3. Claude Code

Конфиг проекта: [`.mcp.json`](.mcp.json).

```bash
export KAITEN_API_TOKEN='ваш-токен'
export KAITEN_WORKSPACE_SLUG='ваша-компания'
claude mcp list
```

Или вручную:

```bash
claude mcp add --transport stdio kaiten -- uvx kaiten-mcp --transport stdio
```

## Skill для работы с Kaiten

MCP-сервер предоставляет инструменты и доступ к Kaiten. Бесплатный [skill](skills/kaiten/SKILL.md)
подсказывает агенту, как находить и изменять карточки, готовить задачи, делать обзор доски
и предлагать улучшения очереди. Установка skill не подключает сервер: сначала настройте MCP.

Сохраните файл skill в `.cursor/skills/kaiten/SKILL.md` своего проекта.
Или скопируйте его из локального клона этого репозитория:

```bash
mkdir -p /path/to/your-project/.cursor/skills/kaiten
cp skills/kaiten/SKILL.md /path/to/your-project/.cursor/skills/kaiten/SKILL.md
```

Замените `/path/to/your-project` на путь своего проекта; перед заменой существующего skill
проверьте его содержимое. Начните новый Agent-чат и убедитесь, что skill доступен.
Cursor может выбирать его для запросов о Kaiten; подробности — в
[документации Cursor](https://cursor.com/docs/skills).
Для другого клиента с поддержкой skills используйте его каталог установки.
Инструкции написаны на английском, но агент отвечает на языке пользователя.

Примеры менеджерских запросов:

- «Сделай обзор доски Product по колонкам и дай ссылки на задачи, требующие внимания».
- «Посмотри очередь Product и предложи, какие описания стоит уточнить. Карточки пока не меняй».
- «Подготовь задачу с критериями готовности на основе этих требований: …».

Обзор отражает доступное текущее состояние доски. Инструменты не предоставляют полной
истории для расчёта throughput за неделю или cycle time.

## Демонстрация

[Сценарий записи в Cursor](docs/demo.md): создать карточку → переместить → получить обзор
демонстрационных задач. Тестовый стенд подготовлен; реальная запись в Cursor ещё не выполнена.
[Подготовка стенда и проверки](CHECKING.md#воспроизводимый-демо-стенд).

## Примеры запросов к агенту

- «Покажи все пространства в Kaiten»
- «Найди доски в пространстве X и создай карточку „Исправить баг логина“»
- «Перенеси задачу #1234 в колонку In Progress»
- «Добавь комментарий к карточке #1234: готово к ревью»
- «Повесь тег „hotfix“ на задачу #1234»

Типовой порядок инструментов:

1. `list_spaces` → `list_boards` → `get_board_structure`
2. `create_task` / `list_tasks` / `get_task` / `update_task` / `move_task`
3. `add_comment` / `add_tag_to_task` при необходимости

## Инструменты MCP

| Инструмент | Назначение |
|------------|------------|
| `list_spaces` | Список пространств (id, title) |
| `list_boards` | Доски пространства |
| `get_board_structure` | Доска, колонки и дорожки одним запросом |
| `list_card_types` | Типы карточек для `create_task` и `update_task` |
| `get_current_user` / `list_users` | Мой профиль и поиск пользователей по `query` или `ids` через запятую |
| `list_task_members` / `add_task_member` / `remove_task_member` | Участники карточки |
| `set_task_responsible` | Назначить ответственного по `user_id`. Kaiten при необходимости добавит участника |
| `get_checklist` / `create_checklist` / `remove_checklist` | Чек-листы карточки |
| `add_checklist_item` / `update_checklist_item` / `remove_checklist_item` | Пункты чек-листа, включая отметку `checked` |
| `list_task_blockers` / `add_task_blocker` / `remove_task_blocker` | Блокировки по причине или связанной карточке |
| `list_columns` | Колонки доски |
| `list_lanes` | Дорожки доски |
| `create_task` | Создать карточку (`title` + `board_id`) |
| `get_task` | Детали задачи с опциями `include_description` и `include_checklists` |
| `list_tasks` | Фильтрованный компактный список (query, board, column, tag, …) |
| `update_task` | Обновление полей (title, description, owner, condition, …) |
| `move_task` | Перемещение (board / column / lane / sort) |
| `add_comment` / `list_comments` | Комментарии |
| `list_tags` / `get_task_tags` | Теги |
| `add_tag_to_task` | Добавить тег **по имени** |
| `remove_tag_from_task` | Снять тег **по id** |

## Удалённый сервер / Docker / Kubernetes

Streamable HTTP:

```bash
uv run kaiten-mcp --transport streamable-http --host 0.0.0.0 --port 8000
```

- Health: `GET /healthz`
- MCP: `POST /mcp`

Сборка Docker из корня репозитория

```bash
docker build -t kaiten-mcp .
docker run --rm -p 127.0.0.1:8000:8000 \
  -e KAITEN_ALLOWED_HOSTS=127.0.0.1:8000,localhost:8000 \
  -e KAITEN_WORKSPACE_SLUG=acme \
  kaiten-mcp
```

Готовый образ `ghcr.io/evvfebruary/kaiten-mcp` приватный. Для загрузки нужны
авторизация в GHCR и права на чтение пакета.

Каждый клиент передаёт свой токен:

```http
Authorization: Bearer <kaiten-api-token>
```

Примеры конфигов:

- [`examples/remote-mcp/cursor.mcp.json`](examples/remote-mcp/cursor.mcp.json)
- [`examples/remote-mcp/claude.mcp.json`](examples/remote-mcp/claude.mcp.json)

Для внешнего доступа через HTTPS сохраните исходный `Host` на прокси. Например,
для сервера `https://kaiten-mcp.example.com/mcp` и браузерного клиента можно задать

```bash
export KAITEN_ALLOWED_HOSTS=kaiten-mcp.example.com
export KAITEN_ALLOWED_ORIGINS=https://app.example.com
```

Списки принимают значения через запятую или JSON-массив строк. Суффикс `:*`
разрешает любой порт. Если задан `KAITEN_ALLOWED_HOSTS`, клиент без `Origin`
может подключиться, а переданный `Origin` должен входить в список разрешённых.
Для настройки `KAITEN_ALLOWED_ORIGINS` нужно задать и `KAITEN_ALLOWED_HOSTS`.

Заметки для Kubernetes:

- Stateless-реплики допустимы (SDK v2, `stateless_http=True`)
- TLS — на Ingress
- Увеличьте proxy/read timeouts для streaming
- Не логируйте заголовок `Authorization`
- У Kaiten лимит порядка ~50 req/s — делите бюджет между репликами

HTTP всегда требует Bearer-токен вызывающего; общий `KAITEN_API_TOKEN` используется только в stdio.
Полноценная MCP OAuth-авторизация пока не реализована.

## Переменные окружения

| Переменная | Обязательна | Описание |
|------------|-------------|----------|
| `KAITEN_API_TOKEN` | Да (stdio) | API-токен; для HTTP — также в `Authorization: Bearer` |
| `KAITEN_WORKSPACE_SLUG` | Да\* | Slug: `acme` → `https://acme.kaiten.ru/api/v1` |
| `KAITEN_BASE_URL` | Да\* | Полный корень API (on-prem); имеет приоритет над slug |
| `KAITEN_HOST` / `KAITEN_PORT` | Нет | Bind для HTTP (по умолчанию `127.0.0.1:8000`) |
| `KAITEN_ALLOWED_HOSTS` | Нет | Допустимые значения Host для `/mcp`, включая порт при его наличии |
| `KAITEN_ALLOWED_ORIGINS` | Нет | Разрешённые Origin со схемой, без пути |
| `KAITEN_MAX_DESCRIPTION_CHARS` | Нет | Максимум символов на страницу описания, по умолчанию 4000 |
| `KAITEN_LOG_LEVEL` | Нет | `DEBUG` \| `INFO` \| `WARNING` \| `ERROR` |
| `KAITEN_LOG_FORMAT` | Нет | `text` \| `json` |
| `KAITEN_LOG_BODIES` | Нет | Компактные redacted-превью в логах |
| `KAITEN_ENABLE_METRICS` | Нет | Метрики размера payload без секретов |

\* Нужен **либо** `KAITEN_WORKSPACE_SLUG`, **либо** `KAITEN_BASE_URL`.

## Экономия токенов

- Размер страницы списка по умолчанию: **20** (макс. **100**)
- В списках нет описаний, вложений и глубоких дублей
- Мутации возвращают id/url и изменённые поля
- Обрезка явная: `truncated`, `next_offset`, `has_more`
- Коротко описанные схемы инструментов

Для длинного описания вызовите `get_task(card_id=1234, include_description=true)`.
Пока есть `description_next_offset`, передавайте его в `description_offset` следующего
вызова. Склейте части без разделителей. Параметр `description_max_chars` позволяет
уменьшить страницу. Для просмотра чек-листов и активных пунктов передайте
`include_checklists=true`. Один чек-лист можно перечитать через `get_checklist`.

Проверка бюджетов размера ответа:

```bash
uv run kaiten-mcp-benchmark
uv run kaiten-mcp-benchmark --check
```

## Логирование

Логи всегда идут в **stderr** (совместимо со stdio MCP).

```bash
export KAITEN_LOG_LEVEL=INFO
export KAITEN_LOG_FORMAT=json
uv run kaiten-mcp --transport stdio --log-format json
```

Полезные события: `server_starting`, `tool_start` / `tool_success` / `tool_error`, `kaiten_request`, `kaiten_rate_limited`.

По умолчанию в журнал попадают имена параметров, размеры ответов и короткий хеш
токена. При `KAITEN_LOG_BODIES=true` в журнал могут попасть тексты задач и данные
пользователей. Включайте этот режим только для диагностики на тестовых данных.

## Разработка

```bash
uv sync --all-groups
uv run ruff format .
uv run ruff check .
uv run ty check
uv run pytest
uv run kaiten-mcp-benchmark --check
```

Проверки совместимости (все 32 инструмента, оба транспорта, документация API):

```bash
uv run kaiten-mcp-check offline
uv run kaiten-mcp-check docs
# После настройки выделенной тестовой доски:
uv run kaiten-mcp-check live
```

[Настройка стенда, ежедневного CI и обновление эталонов — CHECKING.md](CHECKING.md).
Live-проверки охватывают 29 инструментов. Изменения участников и назначения ответственного проверяются только автономно.

Публикация релизов (PyPI, GHCR, Official MCP Registry) описана в [RELEASING.md](RELEASING.md).

## Структура

```text
src/kaiten_mcp/
  api/           # HTTP-клиент и адаптеры эндпоинтов
  tools/         # MCP-инструменты
  auth.py        # Токен на запрос
  config.py      # Настройки
  presentation.py
  metrics.py
  server.py
  __main__.py
tests/
benchmarks/
examples/remote-mcp/
server.json      # Official MCP Registry metadata
RELEASING.md
```

## Безопасность

- Для HTTP токен берётся из Bearer-заголовка; для stdio — из `KAITEN_API_TOKEN`
- Сервер не пишет токены на диск
- Предпочитайте переменные окружения, а не хардкод в MCP JSON
- Права на стороне Kaiten определяются токеном вызывающего

## FAQ

**Как подключить Kaiten к Cursor?**  
Установите зависимости через `uv`, задайте `KAITEN_API_TOKEN` и `KAITEN_WORKSPACE_SLUG`, перезапустите Cursor — конфиг уже в [`.cursor/mcp.json`](.cursor/mcp.json).

**Где взять API-токен Kaiten?**  
В вашем инстансе: Профиль → API-ключ (`https://<компания>.kaiten.ru/profile/api-key`). OAuth у публичного API Kaiten для этого сценария не используется.

**Чем этот сервер отличается от других kaiten-mcp?**  
Фокус на **компактных ответах** и экономии контекста модели, плюс готовый remote Streamable HTTP для команды без хранения токенов на сервере.

**Можно ли развернуть для всей команды?**  
Да: Docker / Kubernetes с `streamable-http`; каждый сотрудник передаёт свой Bearer-токен в заголовке.

**Работает ли с on-prem Kaiten?**  
Да — задайте `KAITEN_BASE_URL` на ваш `/api/v1`.

## Лицензия

[MIT](LICENSE)
