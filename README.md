# Слой

Канбан-система с независимым размещением одной задачи на нескольких досках. На шаге 12 доступны регистрация, личные и общие доски, приглашения, колонки, задачи, перетаскивание и личные входящие. Чтобы увидеть правки другого пользователя, пока обновите страницу.

## Запуск

В корне репозитория выполните `docker compose up`. Нужен Docker с Compose v2. При первой сборке требуется интернет. После изменений кода используйте `docker compose up --build`.

- [Страница запуска](http://localhost:8080) и [Swagger UI](http://localhost:8080/api/docs).
- [Проверка процесса](http://localhost:8080/api/v1/health) работает независимо от PostgreSQL.
- [Готовность API](http://localhost:8080/api/v1/ready) выполняет SELECT 1 под ролью приложения. При недоступной БД возвращает HTTP 503. Compose ждёт успешного ответа перед стартом frontend.

По умолчанию опубликован только локальный порт 8080. Задайте APP_PORT в .env по образцу [.env.example](.env.example), если нужен другой порт. Команда `docker compose down` останавливает окружение с сохранением данных.

## Как проверить доску

1. Создайте два аккаунта в разных профилях браузера. Под первым аккаунтом создайте доски «Роадмап» и «Спринт». Добавьте по две колонки.
2. На «Спринте» нажмите «Пригласить» и введите email второго пользователя. После обновления списка ему доступен только «Спринт».
3. В первом аккаунте перейдите во «Входящие», введите название и нажмите Enter. Откройте задачу и добавьте на «Спринт». В карточке на доске добавьте ещё одно размещение на «Роадмапе».
4. Переместите карточку на «Спринте» и измените описание. На «Роадмапе» останется прежняя колонка с новым описанием. Для перемещения на телефоне используйте список колонок в открытой задаче.
5. Снимите оба размещения кнопками с минусом. Задача вернётся во входящие создателя. Входящие вычисляются по отсутствию размещений. API использует GET и POST /api/v1/inbox, а для распределения POST /api/v1/tasks/{tid}/placements/{bid}.

## PostgreSQL и миграции

PostgreSQL создаёт базу kanban. Одноразовый provision создаёт роли, выдаёт случайные пароли и готовит схему kanban. Затем migrations выполняет Alembic upgrade head под kanban_migrator. После успешного завершения стартует backend под системным UID 10001 с ролью kanban_app. Код завершения 0 для provision и migrations означает штатную работу.

Храните вместе тома pgdata, credentials, migration-secret и app-secret. Backend и мигратор получают отдельные тома только для чтения. Для запуска Python вне Docker передайте через окружение DB_HOST, DB_PORT, DB_NAME, DB_USER и DB_PASSWORD. По умолчанию используются postgres, 5432, kanban и kanban_app. Пароль обязателен, в контейнере он читается из /run/secrets/DB_PASSWORD. Порт БД наружу не проброшен.

Из backend создавайте миграции командой `uv run alembic revision -m "description"`. Регистрируйте модели в метаданных Base при добавлении модулей. Для проверки текущей ревизии в запущенном окружении используйте `docker compose run --rm --no-deps migrations .venv/bin/alembic current`.

## Проверки

В backend с uv и Python 3.13 выполните следующие команды.

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests migrations
uv run pytest
```

Локальный pytest пропускает интеграционные тесты без RUN_DB_TESTS=1. Для полного прогона из корня используйте отдельный проект Compose с базой kanban_test и собственными томами. Сначала соберите образы, чтобы новые миграции попали в тестовое окружение.

```sh
docker compose -p kanban-test -f compose.yaml -f compose.test.yaml build migrations tests
docker compose -p kanban-test -f compose.yaml -f compose.test.yaml run --rm tests
docker compose -p kanban-test -f compose.yaml -f compose.test.yaml down
```

В frontend нужны Node.js 22.12+ и npm. Выполните `npm ci`, затем `npm run lint` и `npm run build`. Для разработки поверх запущенного Compose используйте `npm run dev`. Vite проксирует /api на локальный порт 8080.

[Архитектура и правила Git](AGENTS.md) · [План веток и критерии приёмки](docs/plan.md)

## Сессии и клиент

Регистрация и вход создают серверную сессию на 30 дней. Для HTTPS задайте SECURE_COOKIE=true. Браузер отправляет X-Kanban со значением web при изменениях. Межсайтовые запросы с таким заголовком требуют preflight, CORS не включён. Для ручной работы в Swagger используйте клиент с этим заголовком.

Для обновления типов запустите в frontend команду `npx openapi-typescript http://localhost:8080/api/openapi.json -o src/shared/schema.ts`, затем `npm run format`.
