# Changelog

2026-12-12 | handler / cli | fixed the `chatapi serve` subcommand (a single-command Typer app collapsed the subcommand into "unexpected extra argument"); added an app callback, a CLI regression test (red-demoed first), and an e2e CI job that starts both servers and runs the Playwright specs. Backend 14 -> 15 tests; all 8 CI jobs green.
2026-12-12 | initial build | streaming chat app: FastAPI backend (auth, message store, rate limiting, SSE streaming) + Next.js frontend. Backend tests green on sqlite + store suite verified against a real local Postgres; `next build` compiles; TTFT p50 4.4 ms (local echo). Playwright e2e (desktop + mobile) 2/2. CI: backend-lint / backend-test (3.12+3.13) / backend-pg / web-build / e2e / attribution / secrets.
