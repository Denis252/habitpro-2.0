import base64
import binascii
import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from app.core.config import settings


def validate_telegram_init_data(
    init_data: str,
    bot_token: str,
    max_age_seconds: int = 86400,
    now: int | None = None,
) -> dict:
    """Validate Telegram WebApp initData and return its decoded user object."""
    if not bot_token:
        raise ValueError("Telegram bot token is not configured")

    try:
        pairs = parse_qsl(init_data, keep_blank_values=True, strict_parsing=True)
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError("Duplicate initData fields are not allowed")

        received_hash = values.pop("hash")
        auth_date = int(values["auth_date"])
        user = json.loads(values["user"])
    except (KeyError, TypeError, ValueError, json.JSONDecodeError, binascii.Error):
        raise ValueError("Malformed Telegram initData") from None

    if len(received_hash) != 64:
        raise ValueError("Invalid Telegram initData hash")

    data_check_string = "\n".join(
        f"{key}={value}" for key, value in sorted(values.items())
    )
    secret_key = hmac.new(
        key=b"WebAppData",
        msg=bot_token.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).digest()
    calculated_hash = hmac.new(
        key=secret_key,
        msg=data_check_string.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        raise ValueError("Telegram initData signature is invalid")

    current_time = int(time.time()) if now is None else now
    if auth_date > current_time + 30:
        raise ValueError("Telegram initData timestamp is in the future")
    if current_time - auth_date > max_age_seconds:
        raise ValueError("Telegram initData has expired")

    if (
        not isinstance(user, dict)
        or not isinstance(user.get("id"), int)
        or isinstance(user.get("id"), bool)
        or user["id"] <= 0
    ):
        raise ValueError("Telegram user data is missing or invalid")

    return user


def _b64url_encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def create_session_token(
    telegram_id: int,
    secret: str | None = None,
    ttl_seconds: int | None = None,
    now: int | None = None,
) -> str:
    signing_secret = secret or settings.app_secret
    if len(signing_secret) < 32 or signing_secret == "development-only-change-me":
        raise ValueError("APP_SECRET must be a unique random value of at least 32 characters")

    if not isinstance(telegram_id, int) or isinstance(telegram_id, bool) or telegram_id <= 0:
        raise ValueError("Telegram user ID must be a positive integer")

    issued_at = int(time.time()) if now is None else now
    lifetime = settings.session_ttl_seconds if ttl_seconds is None else ttl_seconds
    if lifetime <= 0:
        raise ValueError("Session lifetime must be positive")
    payload = json.dumps(
        {"sub": telegram_id, "iat": issued_at, "exp": issued_at + lifetime},
        separators=(",", ":"),
    ).encode("utf-8")
    encoded_payload = _b64url_encode(payload)
    signature = hmac.new(
        signing_secret.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{encoded_payload}.{_b64url_encode(signature)}"


def verify_session_token(
    token: str,
    secret: str | None = None,
    now: int | None = None,
) -> int:
    signing_secret = secret or settings.app_secret
    if len(signing_secret) < 32 or signing_secret == "development-only-change-me":
        raise ValueError("Session signing secret is not configured")

    try:
        encoded_payload, encoded_signature = token.split(".", 1)
        supplied_signature = _b64url_decode(encoded_signature)
        expected_signature = hmac.new(
            signing_secret.encode("utf-8"),
            encoded_payload.encode("ascii"),
            hashlib.sha256,
        ).digest()
        if not hmac.compare_digest(expected_signature, supplied_signature):
            raise ValueError("Invalid session signature")

        payload = json.loads(_b64url_decode(encoded_payload))
        telegram_id = payload["sub"]
        expires_at = payload["exp"]
        issued_at = payload["iat"]
        current_time = int(time.time()) if now is None else now
        if not isinstance(telegram_id, int) or telegram_id <= 0:
            raise ValueError("Invalid session subject")
        if not isinstance(expires_at, int) or not isinstance(issued_at, int):
            raise ValueError("Invalid session timestamps")
        if expires_at <= current_time or issued_at > current_time + 30:
            raise ValueError("Session expired or issued in the future")
        return telegram_id
    except (KeyError, TypeError, ValueError, json.JSONDecodeError, binascii.Error):
        raise ValueError("Invalid or expired session") from None
