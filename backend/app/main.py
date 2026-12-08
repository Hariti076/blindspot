from __future__ import annotations

import os
import threading

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .audit_routes import router as audit_router
from .auth_routes import router as auth_router
from .browsercheck import last_error, playwright_status
from .db import init_db

app = FastAPI(title="Blindspot")
origin = os.environ.get("CORS_ORIGIN", "").strip()
if origin:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
app.include_router(auth_router)
app.include_router(audit_router)


@app.on_event("startup")
def startup() -> None:
    init_db()
    # Probe off the startup path so Render's health check is not blocked, and so
    # Chromium does not compete with import/DB work for the free-tier 512 MB.
    threading.Thread(target=playwright_status, name="playwright-warmup", daemon=True).start()


@app.get("/api/health")
def health() -> dict:
    ready, version = playwright_status()
    payload: dict = {"ok": True, "playwright": ready}
    if version and version != "missing":
        payload["playwright_version"] = version
    if not ready:
        error = last_error()
        if error:
            payload["playwright_error"] = error
    return payload
