import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Job

logger = logging.getLogger("widget.worker")


@dataclass(frozen=True)
class ClaimedJob:
    id: UUID
    submission_id: UUID
    token: UUID


def fail_permanently(job: Job, now: datetime):
    job.status = "failed"
    job.lock_token = None
    job.locked_at = None
    job.alerted_at = now
    # Persistent state + a structured critical log form the local failure alert.
    logger.critical("job_failed job_id=%s submission_id=%s", job.id, job.submission_id)


def claim_next(session: Session, settings: Settings, now=None) -> ClaimedJob | None:
    now = now or datetime.now(UTC)
    job = session.scalar(
        select(Job)
        .where(
            or_(
                and_(Job.status == "pending", Job.available_at <= now),
                and_(
                    Job.status == "running",
                    Job.locked_at < now - timedelta(seconds=settings.job_lease_seconds),
                ),
            )
        )
        .order_by(Job.available_at, Job.id)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    if job is None:
        session.commit()
        return None
    if job.attempts >= job.max_attempts:
        job.last_error = "LeaseExpiredAfterFinalAttempt"
        fail_permanently(job, now)
        session.commit()
        return None
    job.status = "running"
    job.locked_at = now
    job.lock_token = uuid4()
    job.attempts += 1
    claimed = ClaimedJob(job.id, job.submission_id, job.lock_token)
    session.commit()
    return claimed


def finish(session: Session, claimed: ClaimedJob, settings: Settings, error=None, now=None) -> bool:
    now = now or datetime.now(UTC)
    job = session.scalar(
        select(Job)
        .where(Job.id == claimed.id, Job.status == "running", Job.lock_token == claimed.token)
        .with_for_update()
    )
    if job is None:
        session.commit()  # An expired worker cannot acknowledge a newer lease.
        return False
    job.lock_token = None
    job.locked_at = None
    if error is None:
        job.status = "succeeded"
        job.last_error = None
    else:
        # Never persist exception messages: they can contain addresses, credentials or payloads.
        job.last_error = type(error).__name__[:100]
        if job.attempts >= job.max_attempts:
            fail_permanently(job, now)
        else:
            job.status = "pending"
            job.available_at = now + timedelta(
                seconds=settings.job_backoff_seconds * 2 ** (job.attempts - 1)
            )
            logger.warning("job_retry job_id=%s attempt=%s", job.id, job.attempts)
    session.commit()
    return True


def send_notification(claimed: ClaimedJob, settings: Settings):
    if settings.notification_mode == "fail":
        raise RuntimeError("Simulated notification failure")
    # Local email substitute: no outbound messages and no lead data in logs.
    logger.info("notification_sent job_id=%s submission_id=%s", claimed.id, claimed.submission_id)


def run_once(factory, settings: Settings, sender=send_notification, now=None) -> bool:
    with factory() as session:
        claimed = claim_next(session, settings, now)
    if claimed is None:
        return False
    error = None
    try:
        sender(claimed, settings)
    except Exception as exc:
        error = exc
    with factory() as session:
        finish(session, claimed, settings, error, now)
    return True
