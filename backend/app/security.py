from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from .config import settings

hasher = PasswordHasher()

EMAIL_RE = re.compile(r"^[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}$", re.IGNORECASE)

COMMON_PASSWORDS = {
    "password",
    "password1",
    "password123",
    "12345678",
    "123456789",
    "1234567890",
    "qwertyui",
    "qwerty123",
    "letmein1",
    "welcome1",
    "admin123",
    "iloveyou",
    "sunshine",
    "princess",
    "football",
    "baseball",
    "dragon12",
    "master12",
    "monkey12",
    "shadow12",
    "abc12345",
    "trustno1",
    "blindspot",
    "changeme",
    "passw0rd",
    "11111111",
    "00000000",
    "secret12",
    "login123",
}


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def validate_email(email: str) -> str:
    cleaned = email.strip().lower()
    if not EMAIL_RE.match(cleaned) or len(cleaned) > 255:
        raise ValueError("Enter a valid email address.")
    return cleaned


def validate_password(password: str) -> None:
    if len(password) < 8 or len(password) > 128:
        raise ValueError("Use at least 8 characters.")
    if password.strip().lower() in COMMON_PASSWORDS:
        raise ValueError("That password is too common.")


def validate_name(name: str) -> str:
    cleaned = " ".join(name.split())
    if not cleaned or len(cleaned) > 80:
        raise ValueError("Enter your name.")
    return cleaned


def encode_token(user_id: int, kind: str, minutes: int) -> tuple[str, str, datetime]:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=minutes)
    jti = secrets.token_hex(16)
    payload = {
        "sub": str(user_id),
        "typ": kind,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm="HS256")
    return token, jti, expires.replace(tzinfo=None)


def decode_token(token: str, kind: str) -> dict:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError as error:
        raise ValueError("Session expired.") from error
    if payload.get("typ") != kind:
        raise ValueError("Session expired.")
    return payload


def new_csrf() -> str:
    return secrets.token_urlsafe(32)
