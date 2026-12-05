"""Authentication, password hashing, signed session tokens, and privacy guards."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import time
from typing import Any

from backend.config import get_session_secret

PBKDF2_ITERATIONS = 200_000
TOKEN_TTL_SECONDS = 7 * 24 * 3600  # 7 days


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    """Hash a password with PBKDF2-HMAC-SHA256 and a random salt."""
    if not salt:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return base64.b64encode(digest).decode("ascii"), salt


def verify_password(password: str, stored_hash: str, salt: str) -> bool:
    """Constant-time verification of a password against stored PBKDF2 hash."""
    computed, _ = hash_password(password, salt)
    return hmac.compare_digest(computed, stored_hash)


def create_session_token(farmer_id: int, phone_or_id: str) -> str:
    """Create an HMAC-SHA256 signed bearer token."""
    payload = {
        "uid": farmer_id,
        "sub": phone_or_id,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    payload_b64 = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    ).decode("ascii").rstrip("=")
    sig = hmac.new(
        get_session_secret(),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload_b64}.{sig}"


def verify_session_token(token: str) -> dict[str, Any] | None:
    """Verify HMAC signature and expiry of a bearer token."""
    if not token or "." not in token:
        return None
    try:
        payload_b64, sig = token.split(".", 1)
        expected_sig = hmac.new(
            get_session_secret(),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            return None
        padding = "=" * ((4 - len(payload_b64) % 4) % 4)
        payload = json.loads(
            base64.urlsafe_b64decode((payload_b64 + padding).encode("ascii")).decode("utf-8")
        )
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def sanitize_optional_aadhaar(raw_value: str | None, consent: bool) -> tuple[str | None, str | None]:
    """
    Enforce privacy-first Aadhaar handling:
    - Collection is strictly optional.
    - Full 12-digit Aadhaar numbers are NEVER stored.
    - Only an explicit consent + 4-digit suffix is allowed if provided.
    """
    if not raw_value or not raw_value.strip():
        return None, None
    cleaned = re.sub(r"[\s-]", "", raw_value.strip())
    if len(cleaned) > 4:
        return None, (
            "For your privacy and security, full 12-digit Aadhaar numbers are never stored. "
            "Leave Aadhaar blank (recommended) or enter only the last 4 digits with consent."
        )
    if not re.fullmatch(r"\d{4}", cleaned):
        return None, "Optional Aadhaar field accepts only the last 4 digits (or leave it empty)."
    if not consent:
        return None, "Please check the optional consent box if you wish to store the last 4 digits."
    return cleaned, None
