"""Cloudflare D1 database wrapper and FastAPI dependency injection helpers."""

from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, Request, status


@dataclass(frozen=True)
class Settings:
    """Runtime configuration resolved from Cloudflare Worker env bindings."""

    session_ttl_seconds: int = 60 * 60 * 24 * 7  # 7 days
    cookie_secure: bool = True
    session_cookie_name: str = "session_token"


def _to_py(value: Any) -> Any:
    """Convert Pyodide JsProxy objects to native Python types when present."""
    if hasattr(value, "to_py"):
        return value.to_py()
    return value


class D1Database:
    """Thin async wrapper around the Cloudflare D1 binding."""

    def __init__(self, binding: Any) -> None:
        self._db = binding

    async def fetch_one(self, sql: str, *params: Any) -> dict[str, Any] | None:
        """Execute a SELECT query and return the first row as a dict, or None."""
        stmt = self._db.prepare(sql)
        if params:
            stmt = stmt.bind(*params)
        row = await stmt.first()
        if not row:
            return None
        py_row = _to_py(row)
        if not py_row:
            return None
        return dict(py_row)

    async def execute(self, sql: str, *params: Any) -> Any:
        """Execute a write statement (INSERT/UPDATE/DELETE) and return metadata."""
        stmt = self._db.prepare(sql)
        if params:
            stmt = stmt.bind(*params)
        return await stmt.run()


def get_db(request: Request) -> D1Database:
    """FastAPI dependency that injects the D1 database from Worker env."""
    env = request.scope.get("env")
    db_binding = getattr(env, "DB", None) if env is not None else None
    if db_binding is None and isinstance(env, dict):
        db_binding = env.get("DB")
    if db_binding is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="D1 database binding 'DB' is not configured.",
        )
    return D1Database(db_binding)


def get_settings(request: Request) -> Settings:
    """FastAPI dependency that reads Worker env variables with safe defaults."""
    env = request.scope.get("env")

    def _read_env(key: str, default: str) -> str:
        if env is None:
            return default
        if isinstance(env, dict):
            return str(env.get(key, default))
        return str(getattr(env, key, default))

    ttl_raw = _read_env("SESSION_TTL_SECONDS", "604800")
    try:
        ttl = max(60, int(ttl_raw))
    except ValueError:
        ttl = 604800

    secure_flag = _read_env("COOKIE_SECURE", "true").lower() == "true"
    # Allow cookies over plain HTTP during local wrangler dev on localhost/127.0.0.1.
    if request.url.scheme == "http" and request.url.hostname in {"localhost", "127.0.0.1"}:
        secure_flag = False

    return Settings(session_ttl_seconds=ttl, cookie_secure=secure_flag)
