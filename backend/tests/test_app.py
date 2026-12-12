import json

from fastapi.testclient import TestClient

from chatapi.app import create_app
from chatapi.config import Settings


def _client(**overrides: object) -> TestClient:
    settings = Settings(stream_token_delay_ms=0, **overrides)  # type: ignore[arg-type]
    return TestClient(create_app(settings))


def _register(client: TestClient, name: str = "alice", pw: str = "hunter2") -> str:
    resp = client.post("/auth/register", json={"username": name, "password": pw})
    assert resp.status_code == 200
    return str(resp.json()["token"])


def _sse_tokens(text: str) -> str:
    out: list[str] = []
    for line in text.splitlines():
        if line.startswith("data: "):
            try:
                obj = json.loads(line.removeprefix("data: "))
            except json.JSONDecodeError:
                continue
            if "token" in obj:
                out.append(obj["token"])
    return "".join(out)


def _conversation_id(text: str) -> int:
    for line in text.splitlines():
        if line.startswith("data: "):
            try:
                obj = json.loads(line.removeprefix("data: "))
            except json.JSONDecodeError:
                continue
            if "conversation_id" in obj:
                return int(obj["conversation_id"])
    raise AssertionError("no conversation_id in stream")


def test_register_login_and_duplicate() -> None:
    client = _client()
    token = _register(client)
    assert token.startswith("sk-")
    assert client.post("/auth/register", json={"username": "alice", "password": "hunter2"}).status_code == 409
    ok = client.post("/auth/login", json={"username": "alice", "password": "hunter2"})
    assert ok.status_code == 200
    assert ok.json()["token"] == token
    assert client.post("/auth/login", json={"username": "alice", "password": "wrong"}).status_code == 401


def test_chat_requires_auth() -> None:
    assert _client().post("/v1/chat", json={"message": "hi"}).status_code == 401


def test_chat_streams_and_persists_history() -> None:
    client = _client()
    headers = {"Authorization": f"Bearer {_register(client)}"}
    resp = client.post("/v1/chat", json={"message": "hello world"}, headers=headers)
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers["content-type"]
    body = resp.text
    assert "event: meta" in body
    assert "event: done" in body
    reply = _sse_tokens(body)
    assert "hello world" in reply

    cid = _conversation_id(body)
    history = client.get(f"/v1/conversations/{cid}/messages", headers=headers)
    assert history.status_code == 200
    msgs = history.json()
    assert msgs[0] == {"role": "user", "content": "hello world"}
    assert msgs[1]["role"] == "assistant"
    assert reply.strip() in msgs[1]["content"]


def test_cannot_read_another_users_conversation() -> None:
    client = _client()
    alice = {"Authorization": f"Bearer {_register(client, 'alice')}"}
    bob = {"Authorization": f"Bearer {_register(client, 'bob')}"}
    body = client.post("/v1/chat", json={"message": "mine"}, headers=alice).text
    cid = _conversation_id(body)
    assert client.get(f"/v1/conversations/{cid}/messages", headers=bob).status_code == 403


def test_rate_limit_returns_429() -> None:
    client = _client(rate_limit_per_minute=2)
    headers = {"Authorization": f"Bearer {_register(client)}"}
    assert client.post("/v1/chat", json={"message": "a"}, headers=headers).status_code == 200
    assert client.post("/v1/chat", json={"message": "b"}, headers=headers).status_code == 200
    assert client.post("/v1/chat", json={"message": "c"}, headers=headers).status_code == 429
