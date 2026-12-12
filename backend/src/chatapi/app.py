"""The HTTP app: register/login, a streaming chat endpoint, and conversation history.

Built by a factory so tests can inject an in-memory store and a controllable clock. Chat replies
stream as server-sent events: a ``meta`` event with the conversation id, then one event per token, then
``done``. The user's message is saved before the stream starts and the assistant's full reply is saved
when it ends, so history always reflects exactly what was sent.
"""
# No `from __future__ import annotations` here: FastAPI must see the real Depends() objects in these
# closure-based route signatures, not stringized annotations it cannot resolve to the inner functions.

import json
import time
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import StreamingResponse

from chatapi.auth import hash_password, new_token, verify_password
from chatapi.config import Settings, get_settings
from chatapi.db import ChatStore, DuplicateUserError, User, make_store
from chatapi.models import ChatRequest, LoginRequest, MessageOut, RegisterRequest, TokenResponse
from chatapi.providers import route
from chatapi.ratelimit import RateLimiter


def _bearer(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=401, detail="empty bearer token")
    return token


def create_app(
    settings: Settings | None = None,
    *,
    store: ChatStore | None = None,
    limiter: RateLimiter | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    store = store or make_store(settings.database_url)
    store.init_schema()
    limiter = limiter or RateLimiter(settings.rate_limit_per_minute)
    delay = settings.stream_token_delay_ms / 1000.0

    app = FastAPI(title="fullstack-ai-chat backend", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def current_user(authorization: Annotated[str | None, Header()] = None) -> User:
        user = store.user_by_token(_bearer(authorization))
        if user is None:
            raise HTTPException(status_code=401, detail="invalid token")
        return user

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/auth/register")
    def register(req: RegisterRequest) -> TokenResponse:
        try:
            user = store.create_user(req.username, hash_password(req.password), new_token())
        except DuplicateUserError as exc:
            raise HTTPException(status_code=409, detail="username already taken") from exc
        return TokenResponse(username=user.username, token=user.token)

    @app.post("/auth/login")
    def login(req: LoginRequest) -> TokenResponse:
        record = store.auth_record(req.username)
        if record is None or not verify_password(req.password, record[1]):
            raise HTTPException(status_code=401, detail="bad credentials")
        return TokenResponse(username=record[0].username, token=record[0].token)

    @app.post("/v1/chat")
    def chat(req: ChatRequest, user: Annotated[User, Depends(current_user)]) -> StreamingResponse:
        if not limiter.allow(user.token):
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        if req.conversation_id is None:
            cid = store.create_conversation(user.id, req.message[:40])
        else:
            owner = store.conversation_owner(req.conversation_id)
            if owner is None:
                raise HTTPException(status_code=404, detail="no such conversation")
            if owner != user.id:
                raise HTTPException(status_code=403, detail="not your conversation")
            cid = req.conversation_id
        store.add_message(cid, "user", req.message)
        provider = route(req.model, settings)

        def events() -> Iterator[str]:
            yield f"event: meta\ndata: {json.dumps({'conversation_id': cid})}\n\n"
            parts: list[str] = []
            for token in provider.stream(req.message):
                parts.append(token)
                yield f"data: {json.dumps({'token': token})}\n\n"
                if delay:
                    time.sleep(delay)
            store.add_message(cid, "assistant", "".join(parts))
            yield "event: done\ndata: {}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream")

    @app.get("/v1/conversations/{conversation_id}/messages")
    def history(conversation_id: int, user: Annotated[User, Depends(current_user)]) -> list[MessageOut]:
        owner = store.conversation_owner(conversation_id)
        if owner is None:
            raise HTTPException(status_code=404, detail="no such conversation")
        if owner != user.id:
            raise HTTPException(status_code=403, detail="not your conversation")
        return [MessageOut(role=m.role, content=m.content) for m in store.messages(conversation_id)]

    return app


app = create_app()
