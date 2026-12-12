"""Measure time-to-first-token (TTFT) against a running chatapi server.

Start the server with a high rate limit, then run this:

    CHATAPI_RATE_LIMIT_PER_MINUTE=100000 uv run chatapi serve      # terminal 1
    uv run python bench/ttft.py --n 50                             # terminal 2

TTFT is the wall time from sending a chat request to receiving the first streamed *token* event (not
the earlier meta event) — the latency a user feels before the reply starts appearing.
"""

from __future__ import annotations

import argparse
import json
import secrets
import statistics
import time

import httpx


def _register(base: str) -> str:
    username = "bench-" + secrets.token_hex(4)
    resp = httpx.post(f"{base}/auth/register", json={"username": username, "password": "benchpass"}, timeout=30.0)
    resp.raise_for_status()
    return str(resp.json()["token"])


def _ttft_ms(base: str, token: str, message: str) -> float:
    start = time.perf_counter()
    with httpx.stream(
        "POST",
        f"{base}/v1/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": message},
        timeout=30.0,
    ) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines():
            if line.startswith("data: "):
                obj = json.loads(line.removeprefix("data: "))
                if "token" in obj:
                    return (time.perf_counter() - start) * 1000.0
    raise RuntimeError("stream ended with no token")


def _percentile(sorted_samples: list[float], q: float) -> float:
    idx = min(len(sorted_samples) - 1, int(q * len(sorted_samples)))
    return sorted_samples[idx]


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure chatapi time-to-first-token.")
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--n", type=int, default=50)
    args = parser.parse_args()

    token = _register(args.base)
    samples = sorted(_ttft_ms(args.base, token, f"hello number {i}") for i in range(args.n))
    print(
        f"TTFT over {args.n} requests (ms): "
        f"p50={statistics.median(samples):.1f}  p95={_percentile(samples, 0.95):.1f}  max={max(samples):.1f}"
    )


if __name__ == "__main__":
    main()
