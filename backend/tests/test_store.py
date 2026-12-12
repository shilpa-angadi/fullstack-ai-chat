import os
from collections.abc import Callable

import pytest

from chatapi.db import ChatStore, DuplicateUserError, PostgresStore, SQLiteStore, make_store


def _sqlite() -> ChatStore:
    store = SQLiteStore(":memory:")
    store.init_schema()
    return store


def _postgres(url: str) -> Callable[[], ChatStore]:
    def make() -> ChatStore:
        store = PostgresStore(url)
        with store._conn.cursor() as cur:  # test needs a clean schema
            cur.execute("DROP TABLE IF EXISTS messages, conversations, users")
        store.init_schema()
        return store

    return make


def _backends() -> list[tuple[str, Callable[[], ChatStore]]]:
    backends: list[tuple[str, Callable[[], ChatStore]]] = [("sqlite", _sqlite)]
    pg_url = os.environ.get("CHATAPI_TEST_PG_URL")
    if pg_url:
        backends.append(("postgres", _postgres(pg_url)))
    return backends


@pytest.fixture(params=_backends(), ids=lambda b: b[0])
def store(request: pytest.FixtureRequest) -> ChatStore:
    return request.param[1]()


def test_user_crud_and_auth_record(store: ChatStore) -> None:
    user = store.create_user("alice", "hash123", "tok-a")
    assert user.username == "alice"
    assert user.token == "tok-a"
    assert user.id > 0
    record = store.auth_record("alice")
    assert record is not None
    assert record[0].id == user.id
    assert record[1] == "hash123"
    assert store.auth_record("nobody") is None
    found = store.user_by_token("tok-a")
    assert found is not None
    assert found.username == "alice"
    assert store.user_by_token("nope") is None


def test_duplicate_username_raises(store: ChatStore) -> None:
    store.create_user("bob", "h", "t1")
    with pytest.raises(DuplicateUserError):
        store.create_user("bob", "h", "t2")


def test_messages_are_ordered_per_conversation(store: ChatStore) -> None:
    user = store.create_user("c", "h", "t")
    cid = store.create_conversation(user.id, "greeting")
    store.add_message(cid, "user", "hello")
    store.add_message(cid, "assistant", "hi there")
    msgs = store.messages(cid)
    assert [m.role for m in msgs] == ["user", "assistant"]
    assert msgs[1].content == "hi there"
    assert store.conversation_owner(cid) == user.id
    assert store.conversation_owner(999) is None


def test_make_store_rejects_unknown_url() -> None:
    with pytest.raises(ValueError, match="unsupported"):
        make_store("mysql://nope")
