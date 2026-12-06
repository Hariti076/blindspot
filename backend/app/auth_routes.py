from __future__ import annotations

import secrets

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .limiter import limiter
from .models import RefreshToken, User, utcnow
from .security import (
    decode_token,
    encode_token,
    hash_password,
    new_csrf,
    validate_email,
    validate_name,
    validate_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth")

GENERIC = "Email or password is incorrect."


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def same(left: str | None, right: str | None) -> bool:
    if not left or not right or len(left) != len(right):
        return False
    return secrets.compare_digest(left, right)


def require_csrf(request: Request) -> None:
    if not same(request.cookies.get("csrf_token"), request.headers.get("x-csrf-token")):
        raise HTTPException(status_code=403, detail="Refresh the page and try again.")


def write_session(response: Response, user: User, db: Session) -> None:
    access, _, _ = encode_token(user.id, "access", settings.access_minutes)
    refresh, jti, expires = encode_token(user.id, "refresh", settings.refresh_days * 24 * 60)
    db.add(RefreshToken(user_id=user.id, jti=jti, expires_at=expires, revoked=False))
    db.commit()
    csrf = request_csrf(response)
    secure = settings.cookie_secure
    response.set_cookie("access_token", access, httponly=True, secure=secure, samesite="lax", max_age=settings.access_minutes * 60, path="/")
    response.set_cookie(
        "refresh_token",
        refresh,
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=settings.refresh_days * 24 * 3600,
        path="/api/auth",
    )
    response.set_cookie("csrf_token", csrf, httponly=False, secure=secure, samesite="lax", max_age=settings.refresh_days * 24 * 3600, path="/")


def request_csrf(response: Response) -> str:
    token = new_csrf()
    return token


def clear_session(response: Response) -> None:
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/api/auth")
    response.delete_cookie("csrf_token", path="/")


def user_payload(user: User, google: bool) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "created_at": user.created_at.isoformat() + "Z",
        "google_enabled": google,
    }


def current_user(request: Request, db: Session) -> User | None:
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        payload = decode_token(token, "access")
    except ValueError:
        return None
    return db.get(User, int(payload["sub"]))


def require_user(request: Request, db: Session = Depends(get_db)) -> User:
    user = current_user(request, db)
    if user is None:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    return user


@router.get("/csrf")
def csrf(response: Response) -> dict:
    token = new_csrf()
    response.set_cookie(
        "csrf_token",
        token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.refresh_days * 24 * 3600,
        path="/",
    )
    return {"csrf_token": token}


@router.get("/config")
def config() -> dict:
    return {"google": bool(settings.google_client_id), "google_client_id": settings.google_client_id or None}


@router.post("/signup")
def signup(body: dict, request: Request, response: Response, db: Session = Depends(get_db)) -> dict:
    limiter.hit(f"auth:{client_ip(request)}")
    require_csrf(request)
    try:
        email = validate_email(str(body.get("email") or ""))
        validate_password(str(body.get("password") or ""))
        name = validate_name(str(body.get("name") or ""))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if db.query(User).filter(User.email == email).one_or_none():
        raise HTTPException(status_code=409, detail="An account with that email already exists.")
    user = User(email=email, name=name, password_hash=hash_password(str(body["password"])), created_at=utcnow())
    db.add(user)
    db.commit()
    db.refresh(user)
    write_session(response, user, db)
    return user_payload(user, bool(settings.google_client_id))


@router.post("/login")
def login(body: dict, request: Request, response: Response, db: Session = Depends(get_db)) -> dict:
    limiter.hit(f"auth:{client_ip(request)}")
    require_csrf(request)
    email = str(body.get("email") or "").strip().lower()
    password = str(body.get("password") or "")
    user = db.query(User).filter(User.email == email).one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail=GENERIC)
    write_session(response, user, db)
    return user_payload(user, bool(settings.google_client_id))


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> dict:
    require_csrf(request)
    token = request.cookies.get("refresh_token")
    if token:
        try:
            payload = decode_token(token, "refresh")
            row = db.query(RefreshToken).filter(RefreshToken.jti == payload["jti"]).one_or_none()
            if row is not None:
                row.revoked = True
                db.commit()
        except ValueError:
            pass
    clear_session(response)
    return {"ok": True}


@router.post("/refresh")
def refresh(request: Request, response: Response, db: Session = Depends(get_db)) -> dict:
    require_csrf(request)
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    try:
        payload = decode_token(token, "refresh")
    except ValueError as error:
        clear_session(response)
        raise HTTPException(status_code=401, detail="Sign in to continue.") from error
    row = db.query(RefreshToken).filter(RefreshToken.jti == payload["jti"]).one_or_none()
    user = db.get(User, int(payload["sub"]))
    if row is None or user is None or row.revoked or row.expires_at < utcnow():
        if user is not None:
            db.query(RefreshToken).filter(RefreshToken.user_id == user.id).update({"revoked": True})
            db.commit()
        clear_session(response)
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    row.revoked = True
    db.commit()
    write_session(response, user, db)
    return user_payload(user, bool(settings.google_client_id))


@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)) -> dict:
    user = current_user(request, db)
    if user is None:
        return {"user": None, "google": bool(settings.google_client_id)}
    return {"user": user_payload(user, bool(settings.google_client_id)), "google": bool(settings.google_client_id)}


@router.delete("/me")
def delete_me(request: Request, response: Response, db: Session = Depends(get_db)) -> dict:
    require_csrf(request)
    user = current_user(request, db)
    if user is None:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    from .models import Audit

    audits = db.query(Audit).filter(Audit.user_id == user.id).all()
    from pathlib import Path

    for audit in audits:
        for stored in (audit.image_path, audit.thumbnail):
            if stored and Path(stored).is_file():
                Path(stored).unlink()
        db.delete(audit)
    db.query(RefreshToken).filter(RefreshToken.user_id == user.id).delete()
    db.delete(user)
    db.commit()
    clear_session(response)
    return {"ok": True}


@router.post("/google")
def google(body: dict, request: Request, response: Response, db: Session = Depends(get_db)) -> dict:
    if not settings.google_client_id:
        raise HTTPException(status_code=404, detail="Google sign-in is not configured.")
    limiter.hit(f"auth:{client_ip(request)}")
    require_csrf(request)
    credential = str(body.get("credential") or "")
    if not credential:
        raise HTTPException(status_code=400, detail="Google did not return a credential.")
    try:
        checked = httpx.get("https://oauth2.googleapis.com/tokeninfo", params={"id_token": credential}, timeout=10)
        checked.raise_for_status()
        info = checked.json()
    except httpx.HTTPError as error:
        raise HTTPException(status_code=401, detail="Google sign-in failed.") from error
    if info.get("aud") != settings.google_client_id or info.get("email_verified") not in {"true", True}:
        raise HTTPException(status_code=401, detail="Google sign-in failed.")
    email = str(info.get("email") or "").lower()
    subject = str(info.get("sub") or "")
    name = str(info.get("name") or email.split("@")[0])
    user = db.query(User).filter((User.google_sub == subject) | (User.email == email)).one_or_none()
    if user is None:
        user = User(email=email, name=name[:80], password_hash=hash_password(secrets.token_urlsafe(32)), google_sub=subject, created_at=utcnow())
        db.add(user)
        db.commit()
        db.refresh(user)
    elif user.google_sub is None:
        user.google_sub = subject
        db.commit()
    write_session(response, user, db)
    return user_payload(user, True)
