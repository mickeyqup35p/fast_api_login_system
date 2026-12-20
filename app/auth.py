"""Authentication routes backed by Cloudflare D1 and HttpOnly session cookies."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.db import D1Database, Settings, get_db, get_settings
from app.schemas import AuthResponse, CredentialsRequest, MessageResponse, UserResponse
from app.security import (
    generate_session_token,
    hash_password,
    hash_token,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_seconds,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


async def _create_session(
    db: D1Database,
    user_id: int,
    settings: Settings,
) -> str:
    raw_token = generate_session_token()
    token_digest = hash_token(raw_token)
    expires_at = (
        datetime.now(timezone.utc) + timedelta(seconds=settings.session_ttl_seconds)
    ).strftime("%Y-%m-%d %H:%M:%S")

    # Opportunistically prune expired sessions for this user.
    await db.execute(
        "DELETE FROM sessions WHERE user_id = ? AND expires_at <= datetime('now');",
        user_id,
    )
    await db.execute(
        "INSERT INTO sessions (user_id, token_hash, expires_at) VALUES (?, ?, ?);",
        user_id,
        token_digest,
        expires_at,
    )
    return raw_token


async def get_current_user(
    request: Request,
    db: D1Database = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> UserResponse:
    """Resolve the currently authenticated user from the HttpOnly session cookie."""
    raw_token = request.cookies.get(settings.session_cookie_name)
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
        )

    row = await db.fetch_one(
        """
        SELECT u.id, u.username, u.created_at
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token_hash = ? AND s.expires_at > datetime('now');
        """,
        hash_token(raw_token),
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session is invalid or has expired.",
        )

    return UserResponse(**row)


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: CredentialsRequest,
    response: Response,
    db: D1Database = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    """Register a new user account and start an authenticated session."""
    existing = await db.fetch_one(
        "SELECT id FROM users WHERE username = ?;",
        payload.username,
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken.",
        )

    password_digest = hash_password(payload.password)
    try:
        await db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?);",
            payload.username,
            password_digest,
        )
    except Exception as exc:
        if "UNIQUE" in str(exc).upper():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username is already taken.",
            ) from exc
        raise

    user_row = await db.fetch_one(
        "SELECT id, username, created_at FROM users WHERE username = ?;",
        payload.username,
    )
    if user_row is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load newly created user.",
        )

    token = await _create_session(db, int(user_row["id"]), settings)
    _set_session_cookie(response, token, settings)
    return AuthResponse(
        message="Registration successful.",
        user=UserResponse(**user_row),
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: CredentialsRequest,
    response: Response,
    db: D1Database = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    """Authenticate an existing user and issue an HttpOnly session cookie."""
    user_row = await db.fetch_one(
        "SELECT id, username, password_hash, created_at FROM users WHERE username = ?;",
        payload.username,
    )
    if user_row is None or not verify_password(
        payload.password, user_row["password_hash"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    token = await _create_session(db, int(user_row["id"]), settings)
    _set_session_cookie(response, token, settings)
    return AuthResponse(
        message="Login successful.",
        user=UserResponse(
            id=user_row["id"],
            username=user_row["username"],
            created_at=user_row["created_at"],
        ),
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    response: Response,
    db: D1Database = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    """Revoke the active session in D1 and clear the session cookie."""
    raw_token = request.cookies.get(settings.session_cookie_name)
    if raw_token:
        await db.execute(
            "DELETE FROM sessions WHERE token_hash = ?;",
            hash_token(raw_token),
        )

    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
    """Return the currently authenticated user's profile."""
    return current_user
