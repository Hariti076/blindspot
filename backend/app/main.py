from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .audit_routes import router as audit_router
from .auth_routes import router as auth_router
from .browsercheck import playwright_status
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
    playwright_status()


@app.get("/api/health")
def health() -> dict:
    ready, _version = playwright_status()
    return {"ok": True, "playwright": ready}
