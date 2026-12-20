"""End-to-end API tests using an in-memory SQLite D1-compatible adapter."""

import sqlite3
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.db import D1Database, Settings, get_db, get_settings
from app.main import app

MIGRATION_FILE = Path(__file__).resolve().parent.parent / "migrations" / "0001_init.sql"


class FakeD1Statement:
    """Mimics Cloudflare D1 prepared statement API on top of sqlite3."""

    def __init__(self, conn: sqlite3.Connection, sql: str) -> None:
        self._conn = conn
        self._sql = sql
        self._params: tuple[Any, ...] = ()

    def bind(self, *params: Any) -> "FakeD1Statement":
        self._params = params
        return self

    async def first(self) -> dict[str, Any] | None:
        cur = self._conn.execute(self._sql, self._params)
        row = cur.fetchone()
        return dict(row) if row is not None else None

    async def run(self) -> dict[str, Any]:
        cur = self._conn.execute(self._sql, self._params)
        self._conn.commit()
        return {"changes": cur.rowcount}


class FakeD1Binding:
    """Mimics Cloudflare env.DB binding backed by an in-memory SQLite database."""

    def __init__(self) -> None:
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.conn.executescript(MIGRATION_FILE.read_text(encoding="utf-8"))

    def prepare(self, sql: str) -> FakeD1Statement:
        return FakeD1Statement(self.conn, sql)


@pytest.fixture()
def client() -> TestClient:
    fake_db = D1Database(FakeD1Binding())

    app.dependency_overrides[get_db] = lambda: fake_db
    app.dependency_overrides[get_settings] = lambda: Settings(
        session_ttl_seconds=3600,
        cookie_secure=False,
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_and_ui(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    page = client.get("/")
    assert page.status_code == 200
    assert "FastAPI 登入系統" in page.text


def test_register_me_logout_login_flow(client: TestClient) -> None:
    # 1. Unauthenticated /me fails
    assert client.get("/api/auth/me").status_code == 401

    # 2. Register a new user
    reg = client.post(
        "/api/auth/register",
        json={"username": "alice_01", "password": "strongpassword123"},
    )
    assert reg.status_code == 201
    assert reg.json()["user"]["username"] == "alice_01"
    assert "session_token" in reg.cookies

    # 3. Duplicate registration returns 409
    dup = client.post(
        "/api/auth/register",
        json={"username": "alice_01", "password": "strongpassword123"},
    )
    assert dup.status_code == 409

    # 4. Authenticated /me succeeds
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["username"] == "alice_01"

    # 5. Logout revokes session
    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    # 6. Wrong password fails
    bad_login = client.post(
        "/api/auth/login",
        json={"username": "alice_01", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    # 7. Valid login succeeds and restores /me
    good_login = client.post(
        "/api/auth/login",
        json={"username": "alice_01", "password": "strongpassword123"},
    )
    assert good_login.status_code == 200
    assert "session_token" in good_login.cookies
    assert client.get("/api/auth/me").status_code == 200


def test_validation_rejects_bad_input(client: TestClient) -> None:
    bad_user = client.post(
        "/api/auth/register",
        json={"username": "ab", "password": "strongpassword123"},
    )
    assert bad_user.status_code == 422

    bad_pass = client.post(
        "/api/auth/register",
        json={"username": "valid_user", "password": "123"},
    )
    assert bad_pass.status_code == 422
