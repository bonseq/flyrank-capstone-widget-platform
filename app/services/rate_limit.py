import hashlib
import hmac
import time
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import case, delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import RateBucket


def check_rate(session: Session, widget_id: UUID, ip: str, settings: Settings, now=None):
    timestamp = time.time() if now is None else now
    duration = settings.rate_limit_window_seconds
    window = int(timestamp) // duration
    key = hmac.new(
        settings.jwt_secret.get_secret_value().encode(),
        f"{widget_id}:{ip}".encode(),
        hashlib.sha256,
    ).hexdigest()
    expires = datetime.fromtimestamp((window + 1) * duration, UTC)
    # Atomic across processes; a forged X-Forwarded-For never selects the bucket.
    statement = insert(RateBucket).values(key=key, window=window, count=1, expires_at=expires)
    count = session.scalar(
        statement.on_conflict_do_update(
            index_elements=["key"],
            set_={
                "count": case((RateBucket.window == window, RateBucket.count + 1), else_=1),
                "window": window,
                "expires_at": expires,
            },
        ).returning(RateBucket.count)
    )
    session.execute(
        delete(RateBucket).where(
            RateBucket.expires_at < datetime.fromtimestamp(timestamp, UTC) - timedelta(minutes=1)
        )
    )
    session.commit()  # A later invalid submission must not undo its rate-limit charge.
    if count > settings.rate_limit_requests:
        retry_after = max(1, int(expires.timestamp() - timestamp) + 1)
        raise HTTPException(
            429,
            "Too many requests. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )
