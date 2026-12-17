import os
from dotenv import load_dotenv

import time
from uuid import uuid4
import httpx
import pytest

load_dotenv()


@pytest.fixture
def client():
    with httpx.Client(
        base_url="http://127.0.0.1:8000/api/", trust_env=False, timeout=15
    ) as http:
        yield http


def account(client):
    data = dict(email=f"{uuid4()}@example.org", password="Password123")
    registration = dict(**data, name="Иван")
    response = client.post("auth/register", json=registration)
    assert response.status_code == 201, response.text
    assert client.post("auth/register", json=registration).status_code == 409
    assert (
        client.post("auth/login", json=dict(data, password="wrongpass")).status_code
        == 401
    )
    token = client.post("auth/login", json=data).json()["access_token"]
    return {"Authorization": "Bearer " + token}


def test_flow(client):
    c = client
    assert c.post("auth/register", json={}).status_code == 422
    assert c.get("users/me").status_code == 401
    assert (
        c.get("auth/verify", headers={"Authorization": "Bearer fake"}).status_code
        == 401
    )
    headers = account(c)
    c.headers.update(headers)
    user = c.get("auth/verify").json()["id"]
    assert c.get("users/me").json()["id"] == user
    assert c.patch("users/me", json={"name": "Ирина"}).json()["name"] == "Ирина"
    assert c.post("projects", json={"title": " "}).status_code == 422
    project = c.post("projects", json={"title": "Release"}).json()["id"]
    p = f"projects/{project}"
    assert c.get(p).json()["owner_id"] == user
    assert c.patch(p, json={"description": "Test"}).json()["description"] == "Test"
    assert c.get("projects").json()[0]["id"] == project
    assert (
        c.post("tasks", json={"project_id": str(uuid4()), "title": "A"}).status_code
        == 404
    )
    body = dict(project_id=project, title="Publish")
    rid = str(uuid4())
    response = c.post("tasks", json=body, headers={"X-Request-ID": rid})
    assert response.headers["x-request-id"] == rid
    assert response.status_code == 201, response.text
    task = response.json()["id"]
    t = f"tasks/{task}"
    assert c.get(t).json()["status"] == "TODO"
    assert c.get("tasks", params={"project_id": project}).json()[0]["id"] == task
    assert c.delete(p).status_code == 409
    for _ in range(60):
        notices = c.get("notifications").json()
        if notices:
            break
        time.sleep(0.25)
    assert (
        len(notices) == 1
        and notices[0]["task_id"] == task
        and not notices[0]["is_read"]
    )
    n = f"notifications/{notices[0]['id']}/read"
    comment = c.post("comments", json=dict(task_id=task, text="Ready")).json()
    assert comment["author_id"] == user
    m = f"comments/{comment['id']}"
    assert c.get("comments", params={"task_id": task}).json() == [comment]
    assert c.patch(m, json={"text": "Go"}).json()["text"] == "Go"
    assert c.delete(t).status_code == 409
    assert c.patch(t, json={"status": "BAD"}).status_code == 422
    changed = c.patch(t, json={"status": "DONE", "priority": "HIGH"}).json()
    assert changed["priority"] == "HIGH" and changed["status"] == "DONE"
    assert c.patch(n).json()["is_read"]
    c.headers.update(account(c))
    assert c.get("notifications").json() == []
    assert c.post("tasks", json=body).status_code == 403
    assert c.get(p).status_code == c.get(t).status_code == 403
    assert c.delete(m).status_code == c.patch(n).status_code == 403
    c.headers.update(headers)
    for path in (m, t, p):
        assert c.delete(path).status_code == 204
    assert c.get(p).status_code == 404


def test_services():
    with httpx.Client(trust_env=False, timeout=10) as client:
        for port in range(8000, 8007):
            if port == 8001:
                port = int(os.getenv("AUTH_HOST_PORT", "8001"))
            for path in ("health", "ready", "docs", "openapi.json"):
                r = client.get(f"http://127.0.0.1:{port}/{path}")
                assert r.status_code == 200, (port, path, r.text)
            if port == 8000:
                spec = r.json()
                assert (
                    sum(
                        len(v)
                        for k, v in spec["paths"].items()
                        if k.startswith("/api/")
                    )
                    == 21
                )
                assert (
                    spec["components"]["securitySchemes"]["HTTPBearer"]["scheme"]
                    == "bearer"
                )
                assert not any(k.startswith("/internal") for k in spec["paths"])
        assert (
            client.post("http://127.0.0.1:8002/internal/users", json={}).status_code
            == 403
        )


def test_duplicate_delivery(client):
    import json
    from common.events import QUEUE, connect
    from common.settings import Settings

    client.headers.update(account(client))
    user = client.get("auth/verify").json()["id"]
    cfg = Settings(service="test", port=9000, jwt_secret="t" * 32)
    if not cfg.rabbitmq_default_pass:
        import subprocess
        from pathlib import Path

        # Use the same local broker settings as Compose without duplicating its password.
        config = subprocess.check_output(
            ["docker", "compose", "config", "--format", "json"],
            cwd=Path(__file__).resolve().parents[1],
        )
        broker = json.loads(config)["services"]["rabbitmq"]["environment"]
        cfg.rabbitmq_default_pass = broker["RABBITMQ_DEFAULT_PASS"]
    connection = connect(cfg)
    try:
        channel = connection.channel()
        channel.confirm_delivery()
        event = dict(
            type="TaskCreated",
            event_id=str(uuid4()),
            user_id=user,
            task_id=str(uuid4()),
            project_id=str(uuid4()),
            title="Replay",
        )
        marker = dict(
            event, event_id=str(uuid4()), task_id=str(uuid4()), title="Marker"
        )
        for message in (event, event, marker):
            channel.basic_publish(
                "", QUEUE, json.dumps(message).encode(), mandatory=True
            )
        for _ in range(40):
            ids = [n["id"] for n in client.get("notifications").json()]
            if marker["event_id"] in ids:
                break
            time.sleep(0.25)
        assert sorted(ids) == sorted([event["event_id"], marker["event_id"]])
    finally:
        connection.close()


def test_browser_assets():
    with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert "text/html" in page.headers["content-type"]
        for path, mime in (("/app.js", "javascript"), ("/style.css", "text/css")):
            assert path in page.text
            asset = client.get(path)
            assert asset.status_code == 200 and asset.content
            assert mime in asset.headers["content-type"]
