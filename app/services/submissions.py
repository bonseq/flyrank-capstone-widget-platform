import hashlib
import json
from uuid import UUID

from email_validator import EmailNotValidError, validate_email
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Job, Submission, Widget
from app.services.geo import GeoEnricher


def active_widget(session: Session, public_id: UUID) -> Widget:
    widget = session.scalar(
        select(Widget).where(Widget.public_id == public_id, Widget.is_active.is_(True))
    )
    if widget is None:
        raise HTTPException(404, "Form unavailable")
    return widget


def validate_data(widget: Widget, data: dict[str, str]) -> dict[str, str]:
    definitions = {f["name"]: f for f in widget.fields}
    if set(data) - set(definitions):
        raise HTTPException(422, "The form contains unknown fields")
    result = {}
    for name, definition in definitions.items():
        value = data.get(name, "").strip()
        if not value and definition.get("required", True):
            raise HTTPException(422, f"Please complete the {name} field")
        if len(value) > definition.get("max_length", 254):
            raise HTTPException(422, f"The {name} field exceeds its maximum length")
        if value and definition["type"] == "email":
            try:
                value = validate_email(value, check_deliverability=False).normalized
            except EmailNotValidError:
                raise HTTPException(
                    422, f"The {name} field must contain a valid email address"
                ) from None
        if value:
            result[name] = value
    return result


def capture(
    session: Session,
    widget: Widget,
    data: dict[str, str],
    key: str,
    ip: str,
    geo: GeoEnricher,
    settings: Settings,
) -> tuple[Submission, bool]:
    # Same key serializes across API processes; no duplicate enrichment, lead or outbox job.
    lock_id = int.from_bytes(
        hashlib.sha256(f"{widget.id}:{key}".encode()).digest()[:8], "big", signed=True
    )
    session.execute(select(func.pg_advisory_xact_lock(lock_id)))
    # Keep the active configuration stable while validating and storing this lead.
    widget = session.scalar(
        select(Widget)
        .where(Widget.id == widget.id, Widget.is_active.is_(True))
        .with_for_update(read=True)
        .execution_options(populate_existing=True)
    )
    if widget is None:
        raise HTTPException(404, "Form unavailable")
    normalized = validate_data(widget, data)
    digest = hashlib.sha256(
        json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    existing = session.scalar(
        select(Submission).where(
            Submission.widget_id == widget.id, Submission.idempotency_key == key
        )
    )
    if existing:
        if existing.request_hash != digest:
            raise HTTPException(
                409, "This idempotency key has already been used with different data"
            )
        session.commit()
        return existing, True
    submission = Submission(
        tenant_id=widget.tenant_id,
        widget_id=widget.id,
        data=normalized,
        geo=geo.lookup(ip),
        idempotency_key=key,
        request_hash=digest,
    )
    session.add(submission)
    session.flush()
    session.add(
        Job(
            tenant_id=widget.tenant_id,
            submission_id=submission.id,
            max_attempts=settings.job_max_attempts,
        )
    )
    session.commit()  # Lead and outbox job are stored atomically; no email on this path.
    session.refresh(submission)
    return submission, False
