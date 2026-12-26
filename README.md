# Слой

Канбан-система с независимым размещением одной задачи на нескольких досках. На этапе bootstrap работает проверка связи React → Caddy → FastAPI. PostgreSQL запускается отдельно. Подключение приложения к БД и миграции запланированы в feature/backend-core.

## Запуск

В корне репозитория выполните `docker compose up`. Нужен Docker с Compose v2. При первой сборке требуется интернет. Откройте [страницу запуска](http://localhost:8080), [Swagger UI](http://localhost:8080/api/docs) или [проверку API](http://localhost:8080/api/v1/health). Статус API показывает доступность процесса FastAPI.

По умолчанию опубликован только локальный порт 8080. Для смены порта задайте APP_PORT в .env по образцу [.env.example](.env.example). При первом запуске контейнер PostgreSQL создаёт базу kanban и случайный пароль. Именованные тома pgdata и credentials сохраняйте вместе. Команда `docker compose down` останавливает окружение с сохранением данных. Для пересборки используйте `docker compose up --build`.

## Локальная разработка

- Backend требует uv и Python 3.13. В backend выполните `uv sync --locked`, затем `uv run pytest`. Проверки качества — `uv run ruff check .`, `uv run ruff format --check .` и `uv run mypy src tests`.
- Frontend требует Node.js 22.12+ и npm. В frontend выполните `npm ci`, затем `npm run lint` и `npm run build`. Для разработки поверх запущенного Compose используйте `npm run dev`. Vite проксирует /api на локальный порт 8080.

[Архитектура и правила Git](AGENTS.md) · [План веток и критерии приёмки](docs/plan.md)
