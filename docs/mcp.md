# API и подключение ИИ

## Токен и проверка

Откройте настройки через имя пользователя внизу боковой панели. Создайте личный токен и сразу скопируйте его. Задайте KANBAN_TOKEN в окружении клиента. Не вставляйте секрет в репозиторий или текст поручения. Токен действует до отзыва. Для отдельного агента рекомендуется отдельная учётная запись с доступом только к нужным доскам.

В [Swagger](http://localhost:8080/api/docs) нажмите Authorize и вставьте токен. Для HTTP используйте Authorization с Bearer. Пример для PowerShell при установленной переменной окружения.

```powershell
$headers = @{ Authorization = "Bearer $env:KANBAN_TOKEN" }
Invoke-RestMethod http://localhost:8080/api/v1/boards -Headers $headers
Invoke-RestMethod "http://localhost:8080/api/v1/tasks?q=API&offset=0&limit=20" -Headers $headers
```

Браузерная сессия требует X-Kanban со значением web для изменяющих запросов. Bearer разрешает операции с данными в рамках прав владельца токена. Управление токенами требует сессии. После отзыва следующий запрос по токену вернёт 401.

## Claude Code

Compose запускает MCP по адресу http://localhost:8080/mcp. Для Claude Code на этой же машине выполните в PowerShell команду ниже. При работе с внешним сервером используйте HTTPS. Учитывайте, что клиент может сохранить заголовок в локальной конфигурации.

```powershell
claude mcp add --transport http --scope local tralalello http://localhost:8080/mcp --header "Authorization: Bearer $env:KANBAN_TOKEN"
claude mcp list
```

В Claude Code проверьте подключение через /mcp. [Справка Claude Code](https://code.claude.com/docs/en/mcp).

Для локального stdio запустите клиент из окружения с KANBAN_TOKEN. Используйте команду uv и аргументы run, --directory, абсолютный путь к mcp-server, --locked, python, server.py. Пример регистрации в Claude Code из корня проекта.

```powershell
claude mcp add --transport stdio --scope local --env "KANBAN_TOKEN=$env:KANBAN_TOKEN" tralalello-local -- uv run --directory "$PWD/mcp-server" --locked python server.py
```

По умолчанию stdio обращается к http://localhost:8080/api/v1. Для другого адреса задайте KANBAN_API. Для клиентов, которым нужен OAuth или которые не передают произвольный Bearer, прямое подключение не реализовано. Подключение из интерфейса ChatGPT не проверено.

## Сценарий

Попросите агента найти «Продуктовый спринт», создать там в первой колонке задачу «Проверить выгрузку», добавить описание, разместить её также на «Роадмапе», затем переместить только в спринте в «Проверка» и показать обе позиции.

| Инструменты | Действия |
|---|---|
| list_boards, list_columns | Получить доступные ID, названия и порядок |
| search_tasks, get_task, list_inbox | Искать с пагинацией и читать общие данные и размещения |
| create_task | Создать во входящих либо в выбранной колонке |
| update_task | Изменить название и описание с версией задачи |
| add_to_board | Добавить ещё одно размещение |
| move_task | Переместить на одной доске с версией размещения |

При конфликте 409 перечитайте задачу и повторно проверьте намерение пользователя. Поле before указывает на ID размещения, перед которым нужно вставить карточку. Если его нет, карточка попадёт в конец.

## Тест клиента SDK

В каталоге mcp-server на одноразовом тестовом стенде выполните обе команды. Каждый запуск создаёт нового тестового пользователя, токен, доску и задачу. Не используйте этот сценарий на рабочем стенде.

```sh
uv run --locked python smoke.py http://localhost:8080 stdio
uv run --locked python smoke.py http://localhost:8080 http://localhost:8080/mcp
```
