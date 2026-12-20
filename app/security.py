"""Pure-Python cryptographic helpers compatible with Cloudflare Python Workers (Pyodide)."""

import hashlib
import hmac
import secrets

PBKDF2_ITERATIONS = 2_000
HASH_PREFIX = "pbkdf2_sha256"


def _pbkdf2_hmac_sha256_pure(password: bytes, salt: bytes, iterations: int) -> bytes:
    """RFC 2898 PBKDF2-HMAC-SHA256 (32-byte dklen) without OpenSSL dependency."""
    u = hmac.new(password, salt + b"\x00\x00\x00\x01", hashlib.sha256).digest()
    result = bytearray(u)
    for _ in range(iterations - 1):
        u = hmac.new(password, u, hashlib.sha256).digest()
        for i in range(32):
            result[i] ^= u[i]
    return bytes(result)


def _derive_key(password: bytes, salt: bytes, iterations: int) -> bytes:
    if hasattr(hashlib, "pbkdf2_hmac"):
        return hashlib.pbkdf2_hmac("sha256", password, salt, iterations)
    return _pbkdf2_hmac_sha256_pure(password, salt, iterations)


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    salt = secrets.token_bytes(16)
    derived = _derive_key(password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"{HASH_PREFIX}${PBKDF2_ITERATIONS}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        prefix, iter_str, salt_hex, hash_hex = stored_hash.split("$", 3)
        if prefix != HASH_PREFIX:
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except (ValueError, TypeError):
        return False

    derived = _derive_key(password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(derived, expected)


def generate_session_token() -> str:
    """Generate a cryptographically secure URL-safe session token."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Hash a session token with SHA-256 before storing or querying in D1."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
