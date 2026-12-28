# 002. Развёртывание Тралалелло на Vercel

Для демостенда нужен единый домен без отдельного VPS. Vercel раздаёт статику Vite и запускает ASGI-функцию в регионе fra1. MCP работает через Streamable HTTP и вызывает тот же REST API с токеном пользователя через httpx ASGITransport. В Docker остаются отдельный процесс MCP, WebSocket и S3.

На Vercel разные запросы могут попасть на разные экземпляры. Клиент ждёт изменения версии пользователя через HTTP до 15 секунд. Внутри функции проверка повторяется каждые две секунды или при локальном событии. Активные вкладки расходуют квоту функций и БД. Для вложений используется приватный Vercel Blob. Из-за [ограничения размера запроса](https://vercel.com/docs/functions/limitations) на стенде доступно 4 МБ на файл. В Compose доступно 25 МБ. Фоновая очистка удалённых объектов выполняется во время работы экземпляра и может задерживаться при простое.

## Подготовка

Понадобятся Python 3.13, uv, Node.js и авторизованный Vercel CLI. Из корня репозитория соберите каталог публикации.

```sh
cd backend
uv sync --locked
cd ../frontend
npm ci
npm run build:vercel
cd ..
python scripts/stage_vercel.py
cd .local/tralalello
uv lock
vercel link
```

Выберите свой проект с пресетом Other. В Production подключите новую пустую PostgreSQL Neon через Marketplace и приватный Blob. Задайте PUBLIC_HOST равным домену без протокола и пути. Для демостенда это tralalello-kanban.vercel.app. В Docker эти параметры Vercel не нужны.

## Миграции и публикация

Из каталога публикации получите переменные во временный файл вне него. Мигратор использует DATABASE_URL_UNPOOLED с TLS. В первый раз он создаёт схему kanban и роль kanban_app со случайным паролем, передаёт KANBAN_DSN в Vercel через stdin как sensitive и запускает Alembic. Для повторного запуска сохраните привязку к тому же проекту и БД. Перед миграцией проверьте выбранный проект.

```sh
vercel env pull ../.env.vercel.production --environment production --yes
cd ../..
backend/.venv/Scripts/python scripts/vercel_db.py
cd .local/tralalello
vercel deploy --prod --yes
```

В Linux и macOS используйте `backend/.venv/bin/python`. После миграции удалите временный файл `.local/.env.vercel.production`. Публикуйте только каталог `.local/tralalello`. Для следующих версий повторите сборку, обновите миграции и опубликуйте из того же каталога. Git push сам по себе этот стенд не обновляет.

Проверьте `/api/v1/ready`, `/api/docs` и отказ 401 на `/mcp` без авторизации. Для наполнения из корня задайте KANBAN_API равным HTTPS-адресу своего API с путём /api/v1 и запустите `uv run --with httpx scripts/seed.py`. Учётные данные сохраняются только в `.local/demo-production.json`. Для браузерной проверки с этими пользователями установите CHECK_PRODUCTION=1 и запустите `python scripts/browser_check.py`.
