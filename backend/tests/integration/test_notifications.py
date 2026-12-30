import os
from secrets import token_hex

import httpx
import pytest

from kanban.bootstrap.config import Settings
from kanban.main import create_app


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="isolated database")
@pytest.mark.asyncio
async def test_notification_lifecycle() -> None:
    settings = Settings()
    assert settings.db_name == "kanban_test"
    app = create_app(settings)

    def client() -> httpx.AsyncClient:
        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test/api/v1/",
            headers={"X-Kanban": "web"},
        )

    async with app.router.lifespan_context(app), client() as a, client() as b, client() as c:
        for person, name in [(a, "Alice"), (b, "Bob"), (c, "Chris")]:
            assert (
                await person.post(
                    "auth/register",
                    json=dict(name=name, email=token_hex(8) + "@example.org", password=token_hex()),
                )
            ).is_success
        bob = (await b.get("auth/me")).json()
        chris = (await c.get("auth/me")).json()
        board = dict(title="Sprint", color="#004422", icon="box")
        bid = (await a.post("boards", json=board)).json()
        url = f"boards/{bid}"
        for user in [bob, chris]:
            assert (await a.post(url + "/members", json=dict(email=user["email"]))).is_success
        feed = "notifications"
        invitation = (await b.get(feed)).json()["items"][0]
        assert invitation["kind"] == "invite" and invitation["board_id"] == bid
        assert (await a.post(feed + "/" + invitation["id"] + "/read")).is_success
        assert (await b.get(feed)).json()["unread"] == 1
        assert (await a.get(feed)).json()["unread"] == 0
        cols = url + "/columns"
        todo = dict(title="Todo", color="#008877")
        start = (await a.put(cols, json=todo)).json()
        review = (await a.put(cols, json=dict(todo, title="Проверка"))).json()
        tid = (await c.post(url + "/tasks", json=dict(title="Test", cid=start))).json()
        task = f"tasks/{tid}"
        fields = dict(priority="high", labels=[], due=None, assignee=bob["id"], checklist=[])
        change = dict(title="Test", description="", fields=fields, version=1)
        assert (await a.patch(task, json=change)).is_success
        fields["due"] = "2027-01-03"
        assert (await a.patch(task, json=change)).status_code == 409
        assert (await a.patch(task, json=dict(change, version=2))).is_success
        thread = task + "/comments"
        assert (await b.post(thread, json=dict(message="Question @Chris"))).is_success
        assert (await a.post(thread, json=dict(message="Answer"))).is_success
        assert (await b.post(thread, json=dict(message="@Alice, спасибо!"))).is_success
        assert (
            await b.patch(task + "/placements/" + bid, json=dict(cid=review, version=1))
        ).is_success

        def kinds(data: list[dict[str, str]]) -> list[str]:
            return [n["kind"] for n in data]

        items = (await a.get(feed)).json()["items"]
        assert kinds(items) == ["review", "mention", "comment"]
        assert items[1]["comment_id"] == (await a.get(thread)).json()[-1]["id"]
        assert (await a.post(feed + "/" + items[1]["id"] + "/read")).is_success
        assert (await a.get(feed + "?limit=1")).json()["unread"] == 2
        assert (await a.post(feed + "/read")).is_success
        assert (await a.get(feed)).json()["unread"] == 0
        assert kinds((await c.get(feed)).json()["items"]) == ["mention", "invite"]
        assert kinds((await b.get(feed)).json()["items"]) == ["reply", "due", "assigned", "invite"]
        # Access to another placement must not reveal a private review or invitation.
        other = (await c.post("boards", json=board)).json()
        other_url = f"boards/{other}"
        assert (await c.post(other_url + "/members", json=dict(email=bob["email"]))).is_success
        other_col = (await c.put(other_url + "/columns", json=todo)).json()
        assert (await c.post(task + "/placements/" + other, json=dict(cid=other_col))).is_success
        assert (await a.delete(url + "/members/" + bob["id"])).is_success
        remaining = (await b.get(feed)).json()["items"]
        assert kinds(remaining) == ["invite", "reply", "due", "assigned"]
        assert all(item["board_id"] == other for item in remaining)
        assert (await c.delete(other_url + "/members/" + bob["id"])).is_success
        assert (await b.get(feed)).json() == dict(items=[], unread=0, more=False)
