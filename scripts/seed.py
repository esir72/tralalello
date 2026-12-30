"""Run via uv run --with httpx scripts/seed.py. Only call the public HTTP API."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from secrets import token_hex, token_urlsafe

import httpx

base = os.getenv("KANBAN_API", "http://localhost:8080/api/v1").rstrip("/")
local = Path(__file__).resolve().parents[1] / ".local"
local.mkdir(exist_ok=True)
path = local / ("demo.json" if base == "http://localhost:8080/api/v1" else "demo-production.json")
if not path.exists():
    users = [
        {
            "email": f"demo-{token_hex(5)}@example.org",
            "password": token_urlsafe(16),
            "name": n,
        }
        for n in ("Александр", "Мария")
    ]
    with path.open("x", encoding="utf-8") as file:
        json.dump({"api": base, "users": users}, file, ensure_ascii=False, indent=2)
    path.chmod(0o600)
state = json.loads(path.read_text(encoding="utf-8"))
if state["api"] != base:
    raise SystemExit("Use a separate demo file for this environment.")
users = state["users"]


def session(user):
    c = httpx.Client(base_url=base + "/", headers={"X-Kanban": "web"}, timeout=40)
    response = c.post("auth/login", json=user)
    if response.status_code == 401:
        c.post("auth/register", json=user).raise_for_status()
    else:
        response.raise_for_status()
    return c


owner, member = map(session, users)


def request(route, body=None, method=None):
    r = owner.request(method or ("POST" if body is not None else "GET"), route, json=body)
    return r.raise_for_status().json()


boards = {b["title"]: b["id"] for b in request("boards")}
people = [
    request("auth/me")["id"],
    member.get("auth/me").raise_for_status().json()["id"],
]
titles = [
    "Продуктовый спринт",
    "Роадмап",
    "Дизайн-система",
    "Исследования",
    "Мобильная версия",
    "Интеграции",
    "Качество",
    "Личные заметки",
]
colors = [
    "#347957",
    "#b46745",
    "#9362ae",
    "#326d86",
    "#447abb",
    "#428477",
    "#b2793a",
    "#9b5b69",
]
lanes = {}
for i, title in enumerate(titles):
    created = title not in boards
    if created:
        boards[title] = request(
            "boards",
            {
                "title": title,
                "color": colors[i],
                "icon": ["rocket", "layers", "leaf", "box", "star"][i % 5],
            },
        )
    bid = boards[title]
    route = f"boards/{bid}/"
    if i < 7 and people[1] not in [p["id"] for p in request(route + "members")]:
        request(route + "members", {"email": users[1]["email"]})
    columns = request(route + "columns")
    existing = {c["title"]: c["id"] for c in columns}
    names = (
        ["Запланировано", "В процессе", "Проверка", "В релизе"]
        if i == 1
        else ["К выполнению", "В работе", "Проверка", "Готово"]
    )
    if created and i == 1 and len(columns) == len(names):
        # Adapt only the freshly created roadmap. Keep user customisations on reruns.
        for column, name in zip(columns, names, strict=True):
            existing[name] = request(
                route + "columns",
                {
                    "cid": column["id"],
                    "title": name,
                    "color": column["color"],
                    "completed": column["completed"],
                },
                "PUT",
            )
    lanes[bid] = [
        existing.get(n)
        or request(
            route + "columns",
            {"title": n, "color": colors[j + 3], "completed": j == 3},
            "PUT",
        )
        for j, n in enumerate(names)
    ]

sprint = [
    "Переработать поиск по задачам",
    "Подготовить экран профиля",
    "Упростить создание доски",
    "Проверить фильтры на телефоне",
    "Собрать обратную связь",
    "Добавить сортировку списка",
    "Обновить иконки навигации",
    "Проверить восстановление сессии",
    "Записать демо для команды",
    "Протестировать импорт карточек",
    "Согласовать палитру меток",
    "Настроить сборку",
    "Уточнить тексты подсказок",
    "Проверить таблицу ролей",
    "Добавить события аналитики",
    "Настроить миграции",
    "Обновить справку",
    "Обсудить результаты спринта",
    "Согласовать план релиза",
    "Подготовить заметки о версии",
]
areas = [
    "поиск",
    "входящие",
    "профиль",
    "фильтры",
    "приглашения",
    "навигация",
    "карточка задачи",
    "колонки",
    "чек-листы",
    "общие доски",
    "метки",
    "сроки",
]
actions = [
    [
        "Спланировать релиз",
        "Оценить затраты",
        "Описать сценарий",
        "Разобрать отзывы",
        "Уточнить зависимости",
        "Выбрать метрики",
    ],
    [
        "Проверить контраст",
        "Обновить макет",
        "Описать состояния",
        "Проверить отступы",
        "Добавить примеры",
        "Согласовать типографику",
    ],
    [
        "Подготовить интервью",
        "Собрать гипотезы",
        "Назначить встречу",
        "Проверить прототип",
        "Свести результаты",
        "Поделиться выводами",
    ],
    [
        "Проверить жесты",
        "Адаптировать вёрстку",
        "Настроить фокус",
        "Измерить отклик",
        "Улучшить прокрутку",
        "Проверить на iOS",
    ],
    [
        "Описать контракт",
        "Добавить документацию",
        "Настроить экспорт",
        "Обработать таймаут",
        "Уточнить права",
        "Проверить клиент",
    ],
    [
        "Написать тесты",
        "Проверить ошибки",
        "Проверить локализацию",
        "Оценить скорость",
        "Обновить тестовые данные",
        "Проверить клавиатуру",
    ],
    [
        "Записать идеи",
        "Посмотреть аналоги",
        "Обдумать улучшения",
        "Собрать вопросы",
        "Проверить черновик",
        "Подготовить доклад",
    ],
]


def seed_board(i):
    bid = boards[titles[i]]
    route = f"boards/{bid}/tasks"
    existing = {t["title"]: t for t in request(route)}
    names = sprint if i == 0 else [f"{verb} · {area}" for verb in actions[i - 1] for area in areas]
    for j, title in enumerate(names):
        if title in existing:
            continue
        cid = lanes[bid][j % 4]
        tid = request(route, {"title": title, "cid": cid})
        if i == 0 or j % 4 == 0:
            labels = ["Дизайн", "Разработка", "Продукт", "Тестирование", "Исследование"]
            steps = [
                {"text": "Обсудить с командой", "done": True},
                {"text": "Проверить результат", "done": j % 4 == 3},
            ]
            fields = {
                "priority": ["high", "normal", "low", "normal"][j % 4],
                "due": (date.today() + timedelta(days=(j % 9) + 1)).isoformat() if j % 3 else None,
                "labels": [labels[j % 5]],
                "checklist": steps if j % 3 == 0 else [],
                "assignee": people[j % 2 if i < 7 else 0],
            }
            request(
                "tasks/" + tid,
                {
                    "title": title,
                    "description": "Подготовить варианты и согласовать с командой."
                    if j % 5 == 0
                    else "",
                    "version": 1,
                    "fields": fields,
                },
                "PATCH",
            )
    print(titles[i], len(names), flush=True)


with ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(seed_board, range(len(titles))))
road = boards[titles[1]]
for t in request(f"boards/{boards[titles[0]]}/tasks"):
    if t["title"] in sprint[:5] and not any(p["board_id"] == road for p in t["placements"]):
        request(f"tasks/{t['id']}/placements/{road}", {"cid": lanes[road][1]})
ids = {task["id"] for title in titles for task in request(f"boards/{boards[title]}/tasks")}
assert len(ids) >= 500
print("Unique tasks:", len(ids), "Credentials:", path)
for c in (owner, member):
    c.post("auth/logout").raise_for_status()
    c.close()
