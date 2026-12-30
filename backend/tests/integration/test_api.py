import os
from io import BytesIO
from secrets import token_hex

import httpx
import pytest
from PIL import Image

from kanban.bootstrap.config import Settings
from kanban.main import create_app

pytestmark = pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="isolated database")


@pytest.mark.asyncio
async def test_workspace() -> None:
    settings = Settings()
    assert settings.db_name == "kanban_test"
    app = create_app(settings)
    transport = httpx.ASGITransport(app=app)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=transport, base_url="http://test/api/v1/") as a,
        httpx.AsyncClient(transport=transport, base_url="http://test/api/v1/") as b,
    ):
        assert (await a.get("events/poll")).status_code == 401
        creds = dict(email=token_hex(8) + "@example.org", password=token_hex())
        body = dict(**creds, name="Alice")
        assert (await a.post("auth/register", json=body)).status_code == 403
        for client in (a, b):
            client.headers["X-Kanban"] = "web"
        assert (await a.post("auth/register", json=body)).status_code == 201
        assert (await b.post("auth/register", json=body)).status_code == 409
        assert (await a.get("auth/me")).json()["name"] == "Alice"
        await a.post("auth/logout")
        assert (await a.get("auth/me")).status_code == 401
        assert (
            await a.post("auth/login", json=dict(creds, password=token_hex()))
        ).status_code == 401
        assert (await a.post("auth/login", json=creds)).status_code == 200
        assert (await a.patch("auth/me", json={"name": "Alisa"})).status_code == 200
        assert (await a.get("auth/me")).json()["name"] == "Alisa"
        other = dict(name="Bob", email=token_hex(8) + "@example.org", password=token_hex())
        assert (await b.post("auth/register", json=other)).status_code == 201
        board = dict(title="Roadmap", color="#004422", icon="box")
        previous = (await a.get("events/poll")).json()
        bid = (await a.post("boards", json=board)).json()
        change_response = await a.get("events/poll", params={"after": previous})
        assert change_response.json() > previous
        assert "no-store" in change_response.headers["cache-control"]
        second = (await a.post("boards", json=board)).json()
        url = f"boards/{bid}"
        assert (await b.get("boards")).json() == []
        assert (await b.delete(url)).status_code == 403
        assert (await a.put(url, json=dict(board, title="Sprint"))).status_code == 200
        assert (await a.get("boards")).json()[0]["title"] == "Sprint" and second != bid
        members = url + "/members"
        invite = dict(email=other["email"])
        assert (await a.post(members, json=invite)).status_code == 200
        assert (await a.post(members, json=invite)).status_code == 409
        assert (await b.post(members, json=invite)).status_code == 403
        assert len((await b.get("boards")).json()) == 1
        bob = (await b.get("auth/me")).json()["id"]
        assert (await a.delete(members + "/" + bob)).status_code == 200
        assert (await b.get(members)).status_code == 403
        assert (await a.post(members, json=invite)).status_code == 200
        links = url + "/invite-links"
        assert (await b.post(links)).status_code == 403
        assert (await b.get(links)).status_code == 403
        first = (await a.post(links)).json()
        lid = first["link"]["id"]
        assert (await a.get(links)).json() == [first["link"]]
        assert (await b.delete(links + "/" + lid)).status_code == 403
        assert (await a.delete(links + "/" + lid)).status_code == 204
        assert (await b.post("invites/accept", json={"code": first["code"]})).status_code == 409
        assert (await a.delete(members + "/" + bob)).status_code == 200
        code = {"code": (await a.post(links)).json()["code"]}
        assert (await a.post("invites/accept", json=code)).json() == bid
        assert (await b.post("invites/preview", json=code)).json() == {
            "title": "Sprint",
            "member": False,
        }
        assert (await b.get(members)).status_code == 403
        assert (await b.post("invites/accept", json=code)).json() == bid
        assert (await b.post("invites/accept", json=code)).status_code == 409
        assert (await b.post(links)).status_code == 403
        assert (await a.get(links)).json() == []
        cols = url + "/columns"
        defaults = (await b.get(cols)).json()
        assert [(c["title"], c["completed"]) for c in defaults] == [
            ("К выполнению", False),
            ("В работе", False),
            ("Проверка", False),
            ("Готово", True),
        ]
        other_columns = (await a.get(f"boards/{second}/columns")).json()
        assert len(other_columns) == 4
        assert not {c["id"] for c in defaults} & {c["id"] for c in other_columns}
        # Work history belongs to one placement, even on a shared task.
        sample = (
            await a.post(url + "/tasks", json={"title": "Cycle", "cid": defaults[1]["id"]})
        ).json()
        endpoint = f"tasks/{sample}"
        placement = endpoint + "/placements/"
        assert (await a.post(placement + second, json={"cid": other_columns[0]["id"]})).is_success

        async def times() -> tuple[str | None, str | None]:
            item = (await a.get(endpoint)).json()
            entries = {p["board_id"]: p for p in item["placements"]}
            assert entries[second]["started_at"] is None and entries[second]["finished_at"] is None
            return entries[bid]["started_at"], entries[bid]["finished_at"]

        started, end = await times()
        assert started and end is None
        for version, stage in enumerate([2, 3, 3, 1], 1):
            resp = await b.patch(
                placement + bid, json={"cid": defaults[stage]["id"], "version": version}
            )
            assert resp.is_success
            current, finished = await times()
            assert current == started
            if version == 2:
                assert finished
                end = finished
            elif version == 3:
                assert finished == end
            else:
                assert finished is None
        assert (await a.delete(endpoint)).is_success
        for column in defaults:
            assert (await a.delete(cols + "/" + column["id"])).is_success
        assert (await a.get(cols)).json() == []
        todo = dict(title="Todo", color="#008877")
        c1 = (await b.put(cols, json=todo)).json()
        c2 = (await a.put(cols, json=dict(todo, title="Done", completed=True))).json()
        c3 = (await a.put(f"boards/{second}/columns", json=todo)).json()
        assert (await a.put(url + "/order", json=[c2, c3])).status_code == 409
        assert (await b.put(url + "/order", json=[c2, c1])).status_code == 200
        assert (await a.get(cols)).json()[0]["id"] == c2
        assert (await b.put(cols, json=dict(todo, cid=c3))).status_code == 409
        backlog_url = url + "/backlog"
        backlog = (await b.put(backlog_url)).json()
        assert (await a.put(backlog_url)).json() == backlog
        assert (await b.put(f"boards/{second}/backlog")).status_code == 403
        assert (await a.put(url + "/order", json=[c2, c1])).is_success
        columns = (await a.get(cols)).json()
        assert [c["id"] for c in columns if c["backlog"]] == [backlog]
        assert (await a.put(cols, json=dict(todo, cid=backlog, completed=True))).status_code == 409
        cards = url + "/tasks"
        idea = (await a.post(cards, json=dict(title="Idea", cid=backlog))).json()
        assert (await b.delete(cols + "/" + backlog)).status_code == 409
        path = f"tasks/{idea}/placements/{bid}"
        assert (await b.patch(path, json=dict(cid=c1, version=1))).is_success
        idea_url = f"tasks/{idea}"
        plan = dict(
            cid=c1,
            version=1,
            placement_version=3,
            title="Idea",
            description="details",
            fields=dict(
                due="2027-01-03", priority="high", checklist=[], labels=["idea"], assignee="keep"
            ),
        )
        assert (await b.get("labels", params={"bid": second})).status_code == 403
        plan["fields"]["label_colors"] = {"idea": "bad"}
        assert (await a.patch(idea_url, json=plan)).status_code == 422
        plan["fields"]["label_colors"] = {"idea": "#118866"}
        plan["fields"]["start_date"] = "2027-01-04"
        assert (await a.patch(idea_url, json=plan)).status_code == 422
        plan["fields"]["start_date"] = "2026-12-29"
        assert (await a.patch(idea_url, json=plan)).is_success
        assert (await b.get(idea_url)).json()["start_date"] == "2026-12-29"
        assert (await b.get("labels", params={"bid": bid})).json() == {"idea": "#118866"}
        assert (await a.get("labels")).json() == {}
        label = dict(name="Review", color="#556677")
        assert (await b.post("labels", params={"bid": second}, json=label)).status_code == 403
        assert (await b.post("labels", params={"bid": bid}, json=label)).is_success
        assert (await a.get("labels", params={"bid": bid})).json()["Review"] == "#556677"
        assert (await a.post("labels", json=label)).json() == {"Review": "#556677"}
        assert (await b.get("labels")).json() == {}
        del plan["fields"]["label_colors"]
        assert (await a.patch(path, json=dict(cid=backlog, version=2))).is_success
        parked = (await a.get(idea_url)).json()
        assert parked["start_date"] is None
        assert parked["due"] is None and parked["version"] == 3 and parked["labels"] == ["idea"]
        assert (await b.post(path + "/plan", json=plan)).status_code == 409
        assert (await b.get(idea_url)).json() == parked
        plan.update(version=3)
        assert (
            await b.post(path + "/plan", json=dict(plan, placement_version=2))
        ).status_code == 409
        assert (await b.post(path + "/plan", json=dict(plan, cid=c3))).status_code == 409
        assert (await b.post(path + "/plan", json=plan)).is_success
        planned = (await a.get(idea_url)).json()
        assert planned["placements"][0]["column_id"] == c1
        assert planned["label_colors"] == {"idea": "#118866"}
        assert planned["start_date"] == "2026-12-29"
        assert planned["priority"] == "high" and planned["due"] == "2027-01-03"
        files_url = idea_url + "/attachments"
        payload = {"file": ("план.txt", b"draft")}
        assert (await b.post(files_url, files={"file": ("empty", b"")})).status_code == 400
        uploaded = await b.post(files_url, files=payload)
        assert uploaded.status_code == 201
        fid = uploaded.json()["id"]
        url_file = files_url + "/" + fid
        assert (await a.get(files_url)).json()[0]["name"] == "план.txt"
        assert (await a.get(url_file)).content == b"draft"
        assert (await a.get(url_file + "/preview")).status_code == 400
        assert (await a.get(idea_url)).json()["attachment_count"] == 1
        assert (await a.delete(url_file)).status_code == 204
        assert (await a.get(idea_url)).json()["attachment_count"] == 0
        assert (await b.get(url_file)).status_code == 403
        assert (await a.delete("tasks/" + idea)).is_success
        tid = (await a.post(cards, json=dict(title="API", cid=c1))).json()
        task = f"tasks/{tid}"
        assert (await a.delete(cols + "/" + c1)).status_code == 409
        assert (await b.get(task)).json()["title"] == "API"
        change = dict(title="New API", description="Test", version=1)
        assert (await b.patch(task, json=change)).status_code == 200
        assert (await a.patch(task, json=change)).status_code == 409
        assert (await b.delete(task)).status_code == 403
        assert (await a.get(cards)).json()[0]["version"] == 2
        target = task + "/placements/" + second
        assert (await a.post(target, json=dict(cid=c3))).status_code == 200
        assert (await a.post(target, json=dict(cid=c3))).status_code == 409
        assert len((await b.get(task)).json()["placements"]) == 1
        assert (await b.delete(target)).status_code == 403
        move = task + "/placements/" + bid
        assert (await b.patch(move, json=dict(cid=c2, version=1))).status_code == 200
        assert (await a.patch(move, json=dict(cid=c1, version=1))).status_code == 409
        details = (await a.get(task)).json()
        number = str(details["number"])
        for q in (number, "#" + number, " № 00" + number + " "):
            hits = (await a.get("tasks", params={"q": q})).json()
            assert [hit["id"] for hit in hits] == [tid]
            assert len(hits[0]["placements"]) == 2
            assert len((await b.get("tasks", params={"q": q})).json()[0]["placements"]) == 1
        assert (await a.get("tasks", params={"q": number, "offset": 1})).json() == []
        assert (await a.get("tasks", params={"q": "9" * 250})).json() == []
        positions = {p["board_id"]: p["column_id"] for p in details["placements"]}
        assert positions == {bid: c2, second: c3}
        assert (
            await b.patch(task, json=dict(change, title="Shared", version=2))
        ).status_code == 200
        assert (await a.get(f"boards/{second}/tasks")).json()[0]["title"] == "Shared"
        personal = (await a.post("inbox", json={"title": "Read docs"})).json()
        assert (await a.get("inbox")).json()[0]["id"] == personal
        personal_number = (await a.get("tasks/" + personal)).json()["number"]
        assert (await b.get("tasks", params={"q": str(personal_number)})).json() == []
        assert (await a.get("tasks", params={"q": str(personal_number)})).json()[0][
            "id"
        ] == personal
        private_files = f"tasks/{personal}/attachments"
        private_upload = await a.post(private_files, files=payload)
        private_url = private_files + "/" + private_upload.json()["id"]
        buf = BytesIO()
        Image.new("RGB", (640, 320)).save(buf, "PNG")
        pic = await a.post(private_files, files={"file": ("test.png", buf.getvalue())})
        image_url = private_files + "/" + pic.json()["id"] + "/preview"
        assert (await b.get(image_url)).status_code == 403
        for thumb, width in [(True, 160), (False, 640)]:
            response = await a.get(image_url, params={"thumbnail": thumb})
            assert response.headers["content-type"] == "image/webp"
            assert Image.open(BytesIO(response.content)).size == (width, width // 2)
        assert (await b.get(private_files)).status_code == 403
        assert (await b.post(private_files, files=payload)).status_code == 403
        assert (await b.get(private_url)).status_code == 403
        assert (await b.delete(private_url)).status_code == 403
        assert (await b.get("inbox")).json() == []
        assert (await b.get("tasks/" + personal)).status_code == 403
        dest = f"tasks/{personal}/placements/{bid}"
        assert (await a.post(dest, json=dict(cid=c3))).status_code == 409
        assert len((await a.get("inbox")).json()) == 1
        assert (await a.post(dest, json=dict(cid=c2))).status_code == 200
        assert (await a.get("inbox")).json() == []
        assert (await b.delete(dest)).status_code == 200
        assert (await a.get("inbox")).json()[0]["id"] == personal
        assert (await b.get("inbox")).json() == []
        token = (await b.post("tokens", json={"name": "Test"})).json()
        token_id = (await b.get("tokens")).json()[0]["id"]
        assert token not in (await b.get("tokens")).text
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test/api/v1/",
            headers={"Authorization": "Bearer " + token},
        ) as agent:
            assert len((await agent.get("tasks?q=Shared&limit=1")).json()) == 1
            assert (await agent.get("tasks?q=Shared&offset=1")).json() == []
            assert (await agent.get("tokens")).status_code == 403
            assert (await agent.get("tasks/" + personal)).status_code == 403
            assert (await agent.post("inbox", json={"title": "via PAT"})).status_code == 201
            assert (await b.delete("tokens/" + token_id)).status_code == 200
            assert (await agent.get("boards")).status_code == 401
        props = dict(
            priority="high",
            labels=["API"],
            due="2027-01-05",
            assignee=bob,
            checklist=[dict(text="Review", done=False)],
        )
        assert (await a.patch(task, json=dict(change, version=3, fields=props))).status_code == 200
        updated = (await b.get(task)).json()
        assert updated["priority"] == "high" and updated["assigned_name"] == "Bob"
        assert updated["checklist"] == props["checklist"]
        assert (await a.post(task + "/comments", json={"message": "Ready"})).status_code == 200
        assert (await b.get(task + "/comments")).json()[0]["message"] == "Ready"
        assert (await b.get("tasks/" + personal + "/comments")).status_code == 403
        assert len((await b.get("my-tasks")).json()) == 1
        assert (await a.get("my-tasks")).json() == []
        assert (
            await a.patch(task, json=dict(change, version=4, fields=dict(props, assignee="")))
        ).is_success
        assert (await b.get("my-tasks")).json() == []
