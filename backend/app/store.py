from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image

from .config import settings
from .detectors import Issue, accessibility_score, detect
from .models import Audit, utcnow


def summarize(issues: list[Issue]) -> dict:
    counts: dict[str, int] = {}
    for issue in issues:
        counts[issue.type] = counts.get(issue.type, 0) + 1
    return {"issues": len(issues), "by_type": counts}


def pack_result(issues: list[Issue], badge: str, source_type: str, note: str, html: str | None = None, verified: str | None = None) -> dict:
    return {
        "badge": badge,
        "source_type": source_type,
        "note": note,
        "score": accessibility_score(issues),
        "summary": summarize(issues),
        "issues": [issue.dump() for issue in issues],
        "html": html,
        "verified": verified,
    }


def save_audit(db, user_id: int, source_type: str, result: dict, image: Image.Image | None = None) -> Audit:
    audit_id = str(uuid.uuid4())
    image_path = None
    thumbnail = None
    if image is not None:
        folder = settings.upload_dir / str(user_id)
        folder.mkdir(parents=True, exist_ok=True)
        image_path = str(folder / f"{audit_id}.png")
        image.convert("RGB").save(image_path, format="PNG")
        thumb = image.convert("RGB")
        thumb.thumbnail((320, 320))
        thumbnail = str(folder / f"{audit_id}-thumb.jpg")
        thumb.save(thumbnail, format="JPEG", quality=80)
    row = Audit(
        id=audit_id,
        user_id=user_id,
        source_type=source_type,
        thumbnail=thumbnail,
        image_path=image_path,
        summary_json=json.dumps(result["summary"]),
        score=result["score"],
        result_json=json.dumps(result),
        created_at=utcnow(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def owned_audit(db, user_id: int, audit_id: str) -> Audit | None:
    return db.query(Audit).filter(Audit.id == audit_id, Audit.user_id == user_id).one_or_none()


def public_audit(row: Audit, include_html: bool = False) -> dict:
    result = json.loads(row.result_json)
    if not include_html:
        result.pop("html", None)
    return {
        "id": row.id,
        "source_type": row.source_type,
        "score": row.score,
        "summary": json.loads(row.summary_json),
        "created_at": row.created_at.isoformat() + "Z",
        "has_image": bool(row.image_path),
        "result": result,
    }


def purge_old_images(db) -> int:
    cutoff = datetime.utcnow() - timedelta(days=settings.image_days)
    rows = db.query(Audit).filter(Audit.created_at < cutoff).all()
    removed = 0
    for row in rows:
        for stored in (row.image_path, row.thumbnail):
            if stored and Path(stored).is_file():
                Path(stored).unlink()
                removed += 1
        row.image_path = None
        row.thumbnail = None
    if rows:
        db.commit()
    return removed
