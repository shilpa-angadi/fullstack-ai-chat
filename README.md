# fullstack-ai-chat

Streaming chat, built like a product: a **FastAPI** backend and a **Next.js** frontend, with
server-sent-event token streaming, sign-in, conversation history in **Postgres**, provider routing,
per-key rate limits, and end-to-end browser tests. It runs **keyless** on a deterministic echo
provider, so the whole thing works offline; point it at a real OpenAI-compatible upstream with one
env var.

## Stack

- **backend/** — FastAPI. `POST /v1/chat` streams tokens as SSE; `/auth/register` + `/auth/login`
  issue API tokens; `/v1/conversations/{id}/messages` returns history. Per-key token-bucket rate
  limiting (`429` when exceeded). History behind a `ChatStore` interface: **SQLite** for local/tests,
  **Postgres** in deployment and CI. Provider routing: `echo` (keyless) or `openai`.
- **web/** — Next.js (App Router, React 19). A streaming chat UI that reads the SSE body and renders
  tokens as they arrive. Light theme, no trackers.
- **bench/** — a time-to-first-token benchmark.

## What is verified (evidence, not claims)

- **Backend: 15 tests green** — auth, rate limiter, store, a CLI regression test, and the full HTTP
  surface (stream + history + auth + cross-user isolation + 429), on SQLite. The store suite also runs
  against **real Postgres** (CI `backend-pg` job; verified locally too).
- **Frontend: `next build` compiles** (type-checked, 4 routes) — CI `web-build` job.
- **Time to first token (local, echo provider, SSE):** `p50 4.4 ms · p95 5.2 ms` over 50 requests.
  Reproduce: run the server, then `uv run python bench/ttft.py --n 50`.
- **End-to-end (Playwright, desktop + mobile): 2/2 green** — register → send a message → watch the
  reply stream in, on Desktop Chrome and Pixel 5 viewports. Runs as the CI **`e2e`** job (starts both
  servers, then runs the specs) and locally with `npm run test:e2e`.

## Run it

```bash
# backend (terminal 1)
cd backend && uv sync && uv run chatapi serve            # http://127.0.0.1:8000

# frontend (terminal 2)
cd web && npm install && npm run dev                     # http://localhost:3000
```

Register in the UI, send a message, watch it stream. Postgres instead of SQLite:
`CHATAPI_DATABASE_URL=postgresql://user:pw@host/db cd backend && uv run chatapi serve`.

## License

MIT © 2026 Shilpa Angadi. No third-party attribution is included in this repository.
