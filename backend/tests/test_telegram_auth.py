import hashlib
import hmac
import json
from urllib.parse import urlencode

import pytest

from app.security.telegram import (
    create_session_token,
    validate_telegram_init_data,
    verify_session_token,
)


BOT_TOKEN = "test-telegram-bot-token"


def signed_init_data(user: dict, auth_date: int) -> str:
    fields = {
        "auth_date": str(auth_date),
        "query_id": "test-query",
        "user": json.dumps(user, separators=(",", ":")),
    }
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret_key = hmac.new(
        key=b"WebAppData",
        msg=BOT_TOKEN.encode(),
        digestmod=hashlib.sha256,
    ).digest()
    signature = hmac.new(
        secret_key,
        check_string.encode(),
        hashlib.sha256,
    ).hexdigest()
    return urlencode({**fields, "hash": signature})


def test_valid_telegram_init_data_returns_user():
    user = {"id": 123456, "first_name": "Habit Tester"}
    init_data = signed_init_data(user, auth_date=1_700_000_000)

    result = validate_telegram_init_data(
        init_data,
        BOT_TOKEN,
        max_age_seconds=300,
        now=1_700_000_100,
    )

    assert result == user


def test_tampered_telegram_init_data_is_rejected():
    init_data = signed_init_data({"id": 123456}, auth_date=1_700_000_000)
    tampered = init_data.replace("123456", "654321")

    with pytest.raises(ValueError, match="signature"):
        validate_telegram_init_data(
            tampered,
            BOT_TOKEN,
            max_age_seconds=300,
            now=1_700_000_100,
        )


def test_expired_telegram_init_data_is_rejected():
    init_data = signed_init_data({"id": 123456}, auth_date=1_700_000_000)

    with pytest.raises(ValueError, match="expired"):
        validate_telegram_init_data(
            init_data,
            BOT_TOKEN,
            max_age_seconds=60,
            now=1_700_000_100,
        )


def test_session_token_round_trip_and_expiration():
    secret = "test-secret-that-is-at-least-32-characters-long"
    token = create_session_token(
        123456,
        secret=secret,
        ttl_seconds=60,
        now=1_700_000_000,
    )

    assert verify_session_token(token, secret=secret, now=1_700_000_030) == 123456
    with pytest.raises(ValueError, match="expired"):
        verify_session_token(token, secret=secret, now=1_700_000_060)


def test_tampered_session_token_is_rejected():
    secret = "test-secret-that-is-at-least-32-characters-long"
    token = create_session_token(123456, secret=secret, now=1_700_000_000)
    tampered = token[:-1] + ("A" if token[-1] != "A" else "B")

    with pytest.raises(ValueError, match="Invalid"):
        verify_session_token(tampered, secret=secret, now=1_700_000_001)
