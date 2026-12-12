from chatapi.ratelimit import RateLimiter


def test_allows_up_to_capacity_then_refuses() -> None:
    clock = [1000.0]
    rl = RateLimiter(per_minute=3, now=lambda: clock[0])
    assert rl.allow("k")
    assert rl.allow("k")
    assert rl.allow("k")
    assert not rl.allow("k")


def test_refills_over_time() -> None:
    clock = [0.0]
    rl = RateLimiter(per_minute=60, now=lambda: clock[0])  # one token per second
    for _ in range(60):
        rl.allow("k")
    assert not rl.allow("k")
    clock[0] = 2.0
    assert rl.allow("k")
    assert rl.allow("k")
    assert not rl.allow("k")


def test_keys_are_independent() -> None:
    clock = [0.0]
    rl = RateLimiter(per_minute=1, now=lambda: clock[0])
    assert rl.allow("a")
    assert not rl.allow("a")
    assert rl.allow("b")
