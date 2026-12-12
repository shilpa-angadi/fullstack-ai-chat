"""The CLI exposes `serve` as a real subcommand.

Regression test for a real bug: a single-command Typer app collapses the
subcommand, so `chatapi serve` failed with "unexpected extra argument (serve)".
The callback in cli.py keeps `serve` addressable. `--help` short-circuits arg
parsing, so the test actually *invokes* serve (with uvicorn patched out) — that
is the path that regressed.
"""

from __future__ import annotations

import uvicorn
from typer.testing import CliRunner

from chatapi.cli import app

runner = CliRunner()


def test_serve_subcommand_actually_runs(monkeypatch) -> None:
    calls: list[tuple] = []
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: calls.append((a, k)))
    result = runner.invoke(app, ["serve", "--host", "127.0.0.1", "--port", "0"])
    assert result.exit_code == 0, result.output
    assert len(calls) == 1
    # the app import string and bound host/port are passed through to uvicorn
    assert calls[0][0][0] == "chatapi.app:app"
    assert calls[0][1]["port"] == 0
