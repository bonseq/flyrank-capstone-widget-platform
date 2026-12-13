from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.config import get_settings
from app.models import Job, Submission
from app.services.jobs import claim_next, finish, run_once
from tests.test_public import public_widget, submit


def create_job(client, auth, session):
    assert submit(client, public_widget(client, auth)).status_code == 201
    return session.scalar(select(Job))


def test_job_success_is_durable_and_not_claimed_twice(client, auth, session):
    job = create_job(client, auth, session)
    settings = get_settings()
    claimed = claim_next(session, settings)
    assert claimed.id == job.id
    assert job.status == "running" and job.attempts == 1
    assert claim_next(session, settings) is None
    assert finish(session, claimed, settings)
    assert job.status == "succeeded"
    assert claim_next(session, settings) is None
    assert not finish(session, claimed, settings)  # An acknowledgement is not reusable.


def test_failed_notification_retries_with_backoff_and_alerts_without_losing_lead(
    client, auth, session, caplog
):
    job = create_job(client, auth, session)
    settings = get_settings()
    now = datetime.now(UTC) + timedelta(seconds=1)
    for attempt in range(1, 4):
        claimed = claim_next(session, settings, now)
        assert claimed is not None and job.attempts == attempt
        finish(session, claimed, settings, RuntimeError("sensitive body must not be saved"), now)
        if attempt < 3:
            assert job.status == "pending"
            assert job.available_at > now
            assert claim_next(session, settings, now) is None
            now = job.available_at + timedelta(seconds=1)
    assert job.status == "failed" and job.alerted_at is not None
    assert job.last_error == "RuntimeError"
    assert "job_failed" in caplog.text
    assert "sensitive body" not in caplog.text
    assert session.get(Submission, job.submission_id) is not None


def test_expired_lease_is_reclaimed_and_old_worker_cannot_acknowledge(client, auth, session):
    job = create_job(client, auth, session)
    settings = get_settings()
    now = datetime.now(UTC) + timedelta(seconds=1)
    old = claim_next(session, settings, now)
    recovered = claim_next(
        session, settings, now + timedelta(seconds=settings.job_lease_seconds + 1)
    )
    assert recovered.id == old.id and recovered.token != old.token
    assert job.attempts == 2
    assert finish(session, old, settings) is False
    assert job.status == "running"
    assert finish(session, recovered, settings)
    assert job.status == "succeeded"


def test_final_attempt_crash_becomes_failed_instead_of_retrying_forever(client, auth, session):
    job = create_job(client, auth, session)
    job.max_attempts = 1
    session.commit()
    settings = get_settings()
    now = datetime.now(UTC) + timedelta(seconds=1)
    assert claim_next(session, settings, now)
    assert (
        claim_next(session, settings, now + timedelta(seconds=settings.job_lease_seconds + 1))
        is None
    )
    assert job.status == "failed"
    assert job.alerted_at is not None


def test_worker_processes_sender_error_outside_the_capture_transaction(client, auth, session):
    from sqlalchemy.orm import Session

    job = create_job(client, auth, session)
    connection = session.connection()

    def factory():
        return Session(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )

    def broken_sender(*_):
        raise OSError("pretend mail transport error")

    assert run_once(factory, get_settings(), sender=broken_sender)
    session.refresh(job)
    assert job.status == "pending" and job.attempts == 1
    assert job.last_error == "OSError"
    assert session.get(Submission, job.submission_id) is not None
