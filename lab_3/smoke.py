"""Check TaskFlow through the public gateway using only Python's standard library."""
import json
import sys
import time
from secrets import token_hex
from urllib.request import Request, urlopen
from uuid import uuid4

base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8080"
token = ""


def request(path, data=None, method=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode() if data is not None else None
    req = Request(base + path, data=body, headers=headers, method=method)
    with urlopen(req, timeout=15) as response:
        print(req.get_method(), path, response.status)
        return json.load(response)


if __name__ == "__main__":
    assert request("/ready")["status"] == "ready"
    credentials = {"email": f"{uuid4()}@example.org", "password": token_hex(16)}
    account = request("/api/auth/register", dict(credentials, name="Lab 3"))
    token = request("/api/auth/login", credentials)["access_token"]
    assert request("/api/users/me")["id"] == account["id"]
    project = request("/api/projects", {"title": "Kubernetes"})
    task = request("/api/tasks", {"title": "Test RabbitMQ", "project_id": project["id"]})
    request("/api/comments", {"task_id": task["id"], "text": "API OK"})
    updated = request("/api/tasks/" + task["id"], {"status": "DONE"}, "PATCH")
    assert updated["status"] == "DONE"
    for _ in range(30):
        notices = request("/api/notifications")
        if notices:
            break
        time.sleep(1)
    assert len(notices) == 1 and notices[0]["task_id"] == task["id"], "Missing or duplicate notification"
    notice = request(f"/api/notifications/{notices[0]['id']}/read", method="PATCH")
    assert notice["is_read"]
    print("TaskFlow API and notification delivery OK")
