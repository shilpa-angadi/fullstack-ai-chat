# chatapi — streaming chat backend

FastAPI backend for the chat app: server-sent-event token streaming, API-key auth, per-key rate
limiting, conversation history, and provider routing. Runs keyless on a deterministic echo provider;
point it at a real OpenAI-compatible upstream with an env var.

History is stored through a small `ChatStore` abstraction: **SQLite** by default (zero setup, used by
the unit tests) and **Postgres** via the same interface (exercised by the CI integration job against
a Postgres service). See the repo root README for the full stack and the time-to-first-token numbers.

```bash
uv sync
uv run chatapi serve                 # http://127.0.0.1:8000
uv run pytest                        # unit tests (SQLite)
uv run python ../bench/ttft.py       # time-to-first-token benchmark (server must be running)
```
