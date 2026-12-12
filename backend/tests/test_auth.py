from chatapi.auth import hash_password, new_token, verify_password


def test_password_hash_roundtrip() -> None:
    stored = hash_password("hunter2")
    assert "$" in stored
    assert stored != "hunter2"
    assert verify_password("hunter2", stored)
    assert not verify_password("wrong", stored)


def test_tokens_are_unique_and_prefixed() -> None:
    assert new_token() != new_token()
    assert new_token().startswith("sk-")
