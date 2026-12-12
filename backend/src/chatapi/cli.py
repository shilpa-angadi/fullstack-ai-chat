"""Command line: run the backend."""

from __future__ import annotations

import typer

app = typer.Typer(add_completion=False, help="Streaming chat backend.")


@app.callback()
def main() -> None:
    """Streaming chat backend (keeps `serve` as a named subcommand)."""


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Run the API (binds localhost by default; configure via CHATAPI_* env vars)."""
    import uvicorn

    uvicorn.run("chatapi.app:app", host=host, port=port)


if __name__ == "__main__":
    app()
