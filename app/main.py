"""FastAPI application entrypoint for Cloudflare Python Workers."""

from fastapi import FastAPI

from app.auth import router as auth_router
from app.ui import router as ui_router

app = FastAPI(
    title="FastAPI D1 Auth",
    version="0.1.0",
    description="Username/password authentication with Cloudflare D1 and HttpOnly cookies.",
)

app.include_router(ui_router)
app.include_router(auth_router)


@app.get("/api/health", tags=["system"])
async def health_check() -> dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok"}


try:
    from workers import asgi

    Default = asgi.entrypoint(app)
except ImportError:
    # Allows importing app.main:app in local pytest without the Workers runtime.
    Default = None
