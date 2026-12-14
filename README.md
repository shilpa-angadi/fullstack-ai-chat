# fullstack-ai-chat

Streaming chat, built like a product: a **FastAPI** backend and a **Next.js** frontend, with
server-sent-event token streaming, sign-in, conversation history in **Postgres**, provider routing,
per-key rate limits, and end-to-end browser tests. It runs **keyless** on a deterministic echo
provider, so the whole thing works offline. Point it at a real OpenAI-compatible upstream with one
env var.

![Register, send a message, and watch the reply stream in token by token](https://raw.githubusercontent.com/shilpa-angadi/fullstack-ai-chat/demo-media/demo.gif)

*Register, send a message, watch the reply stream in over SSE. Keyless echo provider, light theme.*

## Stack

- **backend/**: FastAPI. `POST /v1/chat` streams tokens as SSE. `/auth/register` and `/auth/login`
  issue API tokens. `/v1/conversations/{id}/messages` returns history. Per-key token-bucket rate
  limiting (`429` when exceeded). History sits behind a `ChatStore` interface: **SQLite** for
  local and tests, **Postgres** in deployment and CI. Provider routing: `echo` (keyless) or `openai`.
- **web/**: Next.js (App Router, React 19). A streaming chat UI that reads the SSE body and renders
  tokens as they arrive. Light theme, no trackers.
- **bench/**: a time-to-first-token benchmark.

## What is verified (evidence, not claims)

- **Backend: 15 tests green.** Auth, rate limiter, store, a CLI regression test, and the full HTTP
  surface (stream, history, auth, cross-user isolation, 429), on SQLite. The store suite also runs
  against **real Postgres** (CI `backend-pg` job, verified locally too).
- **Frontend: `next build` compiles** (type-checked, 4 routes), via the CI `web-build` job.
- **Time to first token (local, echo provider, SSE): p50 ~3.7 ms, p95 ~4.8 ms** over 50 requests
  (varies by machine). The server needs a high rate limit so the 50 back-to-back requests are not
  throttled. Reproduce:
  ```bash
  cd backend && CHATAPI_RATE_LIMIT_PER_MINUTE=100000 uv run chatapi serve   # terminal 1
  uv run --project backend python bench/ttft.py --n 50                      # terminal 2, repo root
  ```
- **End-to-end (Playwright, desktop + mobile): 2/2 green.** Register, send a message, watch the
  reply stream in, on Desktop Chrome and Pixel 5 viewports. Runs as the CI **`e2e`** job (it starts
  both servers, then runs the specs) and locally with `npm run test:e2e`.

## Run it

```bash
# backend (terminal 1)
cd backend && uv sync && uv run chatapi serve            # http://127.0.0.1:8000

# frontend (terminal 2)
cd web && npm install && npm run dev                     # http://localhost:3000
```

Register in the UI, send a message, watch it stream. To use Postgres instead of SQLite, set
`CHATAPI_DATABASE_URL=postgresql://user:pw@host/db` before `uv run chatapi serve`.

## Demo recording

The GIF above is recorded by Playwright (`web/playwright.demo.config.ts` drives
`web/demo/walkthrough.spec.ts`), converted to a GIF with ffmpeg, and published on the `demo-media`
branch. The `demo` workflow regenerates it.

## License

MIT (c) 2026 Shilpa Angadi. No third-party attribution is included in this repository.
