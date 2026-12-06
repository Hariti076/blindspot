from __future__ import annotations

import asyncio
import io
import json
import os
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse, Response as RawResponse
from PIL import Image
from sqlalchemy.orm import Session

from .auth_routes import client_ip, require_csrf, require_user
from .config import settings
from .db import get_db
from .detectors import Issue, detect, probe_from_ground_truth
from .limiter import limiter
from .models import Audit, User
from .pixels import sniff_image, verify_candidate
from .probe import PROBE_JS
from .reports import markdown_report, pdf_report
from .ssrf import SsrfError, check_url
from .store import owned_audit, pack_result, public_audit, purge_old_images, save_audit
from .verify import inject_style, scope_fix_css, verification_label

router = APIRouter(prefix="/api")

SAMPLE_IDS = {
    "pricing-low_contrast-easy-mobile-0001",
    "pricing-misalignment-easy-desktop-0001",
    "pricing-small_tap_target-easy-desktop-0001",
}
MAX_IMAGE = 8 * 1024 * 1024
MAX_PAGE = 5 * 1024 * 1024
ESTIMATE_NOTE = "Screenshot findings are estimates. A vision model suggested them and a pixel check dropped anything the image does not support."
MEASURED_NOTE = "Measured from the rendered page with getBoundingClientRect and getComputedStyle."


def _ground_truth_row(task_id: str) -> dict | None:
    if not settings.ground_truth.is_file():
        return None
    with settings.ground_truth.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("id") == task_id:
                return row
    return None


def _issues_from_verified(candidates: list[dict], image: Image.Image) -> list[Issue]:
    issues: list[Issue] = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        kept = verify_candidate(image, candidate)
        if kept is None:
            continue
        kind = kept.get("type")
        box = kept.get("box")
        probe: dict = {"nodes": [], "controls": [], "groups": [], "images": [], "fields": []}
        if kind == "low_contrast":
            probe["nodes"].append(
                {
                    "text": kept.get("summary") or "Text",
                    "fg": kept["fg"],
                    "bg": kept["bg"],
                    "font_size": 24 if kept.get("large_text") else 16,
                    "font_weight": 400,
                    "scroll_w": 40,
                    "client_w": 40,
                    "scroll_h": 20,
                    "client_h": 20,
                    "box": box,
                }
            )
        elif kind == "small_tap_target":
            probe["controls"].append({"text": kept.get("summary") or "Control", "w": kept.get("width_px") or 24, "h": kept.get("height_px") or 24, "box": box})
        elif kind == "text_overflow":
            probe["nodes"].append(
                {
                    "text": kept.get("summary") or "Text",
                    "fg": [20, 20, 20],
                    "bg": [250, 250, 250],
                    "font_size": 16,
                    "font_weight": 400,
                    "scroll_w": 140,
                    "client_w": 80,
                    "scroll_h": 20,
                    "client_h": 20,
                    "box": box,
                }
            )
        elif kind == "misalignment":
            probe["groups"].append(
                {
                    "name": "group",
                    "mode": "edge",
                    "items": [
                        {"text": "A", "left": 0, "inset": 0},
                        {"text": "B", "left": 0, "inset": 0},
                        {"text": kept.get("summary") or "Item", "left": 24, "inset": 24, "box": box},
                    ],
                }
            )
        else:
            continue
        found = detect(probe)
        if not found:
            continue
        issue = found[0]
        issue.measured = False
        issue.confidence = float(kept.get("confidence") or 0.5)
        issue.detail = "Estimated. " + issue.detail
        issues.append(issue)
    return issues


def _vision(image_bytes: bytes, mime: str, api_key: str) -> list[dict]:
    prompt = (
        "You audit a UI screenshot for accessibility. Return JSON only: "
        '{"issues":[{"type":"low_contrast|small_tap_target|text_overflow|misalignment",'
        '"summary":"short","box":{"x":0,"y":0,"w":0.1,"h":0.1},"confidence":0.5,"large_text":false}]} '
        "Boxes are fractions of the image from 0 to 1. Do not invent issues you cannot see."
    )
    body = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime, "data": __import__("base64").b64encode(image_bytes).decode("ascii")}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
    }
    try:
        response = httpx.post(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
            params={"key": api_key},
            json=body,
            timeout=40,
        )
        response.raise_for_status()
        payload = response.json()
        text = payload["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
    except Exception as error:
        raise HTTPException(status_code=502, detail="The vision model did not return a usable result. Check the API key and try again.") from error
    issues = parsed.get("issues") if isinstance(parsed, dict) else None
    return issues if isinstance(issues, list) else []


def chromium_args() -> list[str]:
    args = ["--disable-dev-shm-usage"]
    geteuid = getattr(os, "geteuid", None)
    if geteuid is not None and geteuid() == 0:
        args.append("--no-sandbox")
    return args


def _render(html: str, width: int, height: int) -> tuple[dict, bytes, str]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise HTTPException(status_code=503, detail="Playwright is not installed, so this page cannot be measured yet.") from error
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=chromium_args())
            page = browser.new_page(viewport={"width": width, "height": height})
            try:
                page.route("**/*", lambda route: route.abort())
                page.set_content(html, wait_until="domcontentloaded", timeout=15000)
                probe = page.evaluate(PROBE_JS)
                marked = page.content()
                shot = page.screenshot(type="png")
                return probe, shot, marked
            finally:
                page.close()
                browser.close()
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=422, detail="The page could not be rendered.") from error


def _fetch_html(url: str) -> str:
    current = url
    for _ in range(4):
        try:
            check_url(current)
        except SsrfError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        try:
            response = httpx.get(
                current,
                timeout=15,
                follow_redirects=False,
                headers={"User-Agent": "BlindspotAudit/1.0", "Cookie": ""},
            )
        except httpx.HTTPError as error:
            raise HTTPException(status_code=422, detail="The page could not be fetched.") from error
        if response.status_code in {301, 302, 303, 307, 308}:
            location = response.headers.get("location")
            if not location:
                raise HTTPException(status_code=422, detail="The page could not be fetched.")
            from urllib.parse import urljoin

            current = urljoin(current, location)
            continue
        if len(response.content) > MAX_PAGE:
            raise HTTPException(status_code=413, detail="That page is larger than 5MB.")
        return response.text
    raise HTTPException(status_code=422, detail="The page redirected too many times.")


@router.post("/audit/sample")
def sample(body: dict, request: Request, response: Response) -> dict:
    if request.cookies.get("sample_used") == "1":
        raise HTTPException(status_code=401, detail="Sign in to run another audit. The free sample has already been used in this browser.")
    task_id = str(body.get("id") or "")
    if task_id not in SAMPLE_IDS:
        raise HTTPException(status_code=400, detail="Pick one of the sample screens.")
    row = _ground_truth_row(task_id)
    if row is None:
        raise HTTPException(status_code=404, detail="That sample is not in the dataset.")
    issues = detect(probe_from_ground_truth(row))
    result = pack_result(issues, "Measured", "sample", "This sample uses the measured ground truth for a Blindspot page.")
    response.set_cookie(
        "sample_used",
        "1",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,
        path="/",
    )
    return {"id": None, "saved": False, "task_id": task_id, "score": result["score"], "result": result}


@router.post("/audit/screenshot")
async def screenshot(
    request: Request,
    response: Response,
    upload: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
    x_gemini_key: str | None = Header(default=None),
) -> dict:
    limiter.hit(f"audit:{user.id}", limit=20)
    limiter.hit(f"audit-ip:{client_ip(request)}", limit=20)
    require_csrf(request)
    if not x_gemini_key:
        raise HTTPException(status_code=400, detail="Add a Gemini API key for this request. It is not stored.")
    payload = await upload.read()
    if len(payload) > MAX_IMAGE:
        raise HTTPException(status_code=413, detail="Images must be 8MB or smaller.")
    mime = sniff_image(payload)
    if mime is None:
        raise HTTPException(status_code=400, detail="Upload a PNG, JPG, or WebP file.")
    try:
        image = Image.open(io.BytesIO(payload))
        image.load()
    except Exception as error:
        raise HTTPException(status_code=400, detail="That file is not a readable image.") from error
    candidates = _vision(payload, mime, x_gemini_key)
    issues = _issues_from_verified(candidates, image)
    result = pack_result(issues, "Estimated", "screenshot", ESTIMATE_NOTE)
    row = save_audit(db, user.id, "screenshot", result, image)
    return public_audit(row)


@router.post("/audit/url")
def audit_url(body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(require_user)) -> dict:
    limiter.hit(f"audit:{user.id}", limit=20)
    limiter.hit(f"audit-ip:{client_ip(request)}", limit=20)
    require_csrf(request)
    url = str(body.get("url") or "")
    html = _fetch_html(url)
    width = 390 if body.get("viewport") == "mobile" else 1280
    height = 844 if body.get("viewport") == "mobile" else 800
    probe, shot, marked = _render(html, width, height)
    issues = detect(probe)
    result = pack_result(issues, "Measured", "url", MEASURED_NOTE, html=marked)
    result["viewport"] = {"width": width, "height": height}
    image = Image.open(io.BytesIO(shot))
    row = save_audit(db, user.id, "url", result, image)
    return public_audit(row)


@router.post("/audit/html")
async def audit_html(
    request: Request,
    upload: UploadFile = File(...),
    viewport: str = Form("desktop"),
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> dict:
    limiter.hit(f"audit:{user.id}", limit=20)
    limiter.hit(f"audit-ip:{client_ip(request)}", limit=20)
    require_csrf(request)
    payload = await upload.read()
    if len(payload) > MAX_PAGE:
        raise HTTPException(status_code=413, detail="HTML must be 5MB or smaller.")
    if b"<html" not in payload.lower() and b"<body" not in payload.lower() and b"<div" not in payload.lower():
        raise HTTPException(status_code=400, detail="That file does not look like HTML.")
    html = payload.decode("utf-8", errors="replace")
    width = 390 if viewport == "mobile" else 1280
    height = 844 if viewport == "mobile" else 800
    probe, shot, marked = await asyncio.to_thread(_render, html, width, height)
    issues = detect(probe)
    result = pack_result(issues, "Measured", "html", MEASURED_NOTE, html=marked)
    result["viewport"] = {"width": width, "height": height}
    image = Image.open(io.BytesIO(shot))
    row = save_audit(db, user.id, "html", result, image)
    return public_audit(row)


@router.get("/history")
def history(
    request: Request,
    source: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
) -> dict:
    purge_old_images(db)
    query = db.query(Audit).filter(Audit.user_id == user.id)
    if source in {"screenshot", "url", "html"}:
        query = query.filter(Audit.source_type == source)
    rows = query.order_by(Audit.created_at.desc()).all()
    return {"audits": [public_audit(row) for row in rows]}


@router.get("/audit/{audit_id}")
def get_audit(audit_id: str, db: Session = Depends(get_db), user: User = Depends(require_user)) -> dict:
    row = owned_audit(db, user.id, audit_id)
    if row is None:
        raise HTTPException(status_code=404, detail="That audit is not available.")
    return public_audit(row)


@router.get("/audit/{audit_id}/image")
def audit_image(audit_id: str, db: Session = Depends(get_db), user: User = Depends(require_user)):
    row = owned_audit(db, user.id, audit_id)
    if row is None or not row.image_path or not Path(row.image_path).is_file():
        raise HTTPException(status_code=404, detail="That image is not available.")
    return FileResponse(row.image_path)


@router.delete("/audit/{audit_id}")
def delete_audit(audit_id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(require_user)) -> dict:
    require_csrf(request)
    row = owned_audit(db, user.id, audit_id)
    if row is None:
        raise HTTPException(status_code=404, detail="That audit is not available.")
    for stored in (row.image_path, row.thumbnail):
        if stored and Path(stored).is_file():
            Path(stored).unlink()
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.post("/audit/fix")
def fix(body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(require_user)) -> dict:
    require_csrf(request)
    row = owned_audit(db, user.id, str(body.get("id") or ""))
    if row is None:
        raise HTTPException(status_code=404, detail="That audit is not available.")
    result = json.loads(row.result_json)
    issue_id = str(body.get("issue_id") or "")
    option_id = str(body.get("option_id") or "")
    issue = next((item for item in result.get("issues") or [] if item.get("id") == issue_id), None)
    if issue is None:
        raise HTTPException(status_code=404, detail="That issue is not on this audit.")
    option = next((item for item in issue.get("fixes") or [] if item.get("id") == option_id), None)
    if option is None:
        raise HTTPException(status_code=404, detail="That fix is not on this issue.")
    css = option.get("css") or ""
    if result.get("badge") == "Estimated" or row.source_type == "screenshot":
        return {"label": "Preview only", "css": css, "verified": None, "audit": public_audit(row)}
    html = result.get("html") or ""
    if not html:
        return {"label": "Preview only", "css": css, "verified": None, "audit": public_audit(row)}
    mark = (issue.get("extra") or {}).get("mark")
    applied = scope_fix_css(css, str(mark) if mark else None)
    styled = inject_style(html, applied)
    viewport = result.get("viewport") or {}
    width = int(viewport.get("width") or 1280)
    height = int(viewport.get("height") or 800)
    probe, shot, marked = _render(styled, width, height)
    issues = detect(probe)
    verified = verification_label(issue, probe)
    updated = pack_result(issues, "Measured", row.source_type, MEASURED_NOTE, html=marked, verified=verified)
    updated["viewport"] = {"width": width, "height": height}
    image = Image.open(io.BytesIO(shot))
    folder = Path(row.image_path).parent if row.image_path else settings.upload_dir / str(user.id)
    folder.mkdir(parents=True, exist_ok=True)
    after_path = str(folder / f"{row.id}-after.png")
    image.convert("RGB").save(after_path, format="PNG")
    updated["after_image"] = True
    updated["applied_css"] = css
    row.result_json = json.dumps(updated)
    row.score = updated["score"]
    row.summary_json = json.dumps(updated["summary"])
    db.commit()
    payload = public_audit(row)
    payload["result"]["verified"] = verified
    return {"label": verified, "css": css, "verified": verified, "audit": payload}


@router.get("/audit/{audit_id}/after")
def after_image(audit_id: str, db: Session = Depends(get_db), user: User = Depends(require_user)):
    row = owned_audit(db, user.id, audit_id)
    if row is None or not row.image_path:
        raise HTTPException(status_code=404, detail="That image is not available.")
    path = Path(row.image_path).with_name(f"{row.id}-after.png")
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Apply a fix to see the after image.")
    return FileResponse(path)


@router.get("/audit/{audit_id}/report")
def report(audit_id: str, format: str = "md", db: Session = Depends(get_db), user: User = Depends(require_user)):
    row = owned_audit(db, user.id, audit_id)
    if row is None:
        raise HTTPException(status_code=404, detail="That audit is not available.")
    audit = public_audit(row)
    if format == "pdf":
        return RawResponse(pdf_report(audit), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{audit_id}.pdf"'})
    if format == "md":
        return PlainTextResponse(markdown_report(audit), headers={"Content-Disposition": f'attachment; filename="{audit_id}.md"'})
    raise HTTPException(status_code=400, detail="Use format=pdf or format=md.")


@router.get("/audit/{audit_id}/fixed")
def fixed_html(audit_id: str, db: Session = Depends(get_db), user: User = Depends(require_user)):
    row = owned_audit(db, user.id, audit_id)
    if row is None:
        raise HTTPException(status_code=404, detail="That audit is not available.")
    result = json.loads(row.result_json)
    html = result.get("html")
    if not html:
        snippets = []
        for issue in result.get("issues") or []:
            fixes = issue.get("fixes") or []
            if fixes and fixes[0].get("css"):
                snippets.append(fixes[0]["css"])
        html = "<!doctype html><html><head><style>" + "\n".join(snippets) + "</style></head><body><p>Preview only. Screenshot audits do not include the original HTML.</p></body></html>"
    return PlainTextResponse(html, headers={"Content-Disposition": f'attachment; filename="{audit_id}.html"'})
