from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Job, RateBucket, Submission, Tenant, User, Widget
from app.seed import seed_demo
from app.services.geo import GeoEnricher
from app.services.jobs import claim_next
from app.services.submissions import active_widget, capture
from tests.conftest import PASSWORDS


@pytest.fixture
def committed_widget(engine):
    # Only the isolated _test database: independent connections must see real commits.
    with Session(engine, expire_on_commit=False) as session:
        seed_demo(session, PASSWORDS)
        public_id = session.scalar(select(Widget.public_id).limit(1))
    try:
        yield public_id
    finally:
        with engine.begin() as connection:
            for model in (Job, Submission, RateBucket, Widget, User, Tenant):
                connection.execute(delete(model))


def record(engine, public_id, key):
    settings = get_settings()
    with Session(engine, expire_on_commit=False) as session:
        widget = active_widget(session, public_id)
        lead, replay = capture(
            session,
            widget,
            {"name": "Ana", "email": "ana@example.com"},
            key,
            "127.0.0.1",
            GeoEnricher(settings),
            settings,
        )
        return lead.id, replay


def test_concurrent_same_key_creates_exactly_one_lead_and_job(engine, committed_widget):
    key = str(uuid4())
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: record(engine, committed_widget, key), range(2)))
    assert results[0][0] == results[1][0]
    assert sorted(replay for _, replay in results) == [False, True]
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Submission)) == 1
        assert session.scalar(select(func.count()).select_from(Job)) == 1


def test_worker_skips_a_row_locked_by_another_process(engine, committed_widget):
    for _ in range(2):
        record(engine, committed_widget, str(uuid4()))
    with Session(engine) as first, Session(engine) as second:
        locked = first.scalar(
            select(Job).order_by(Job.available_at, Job.id).with_for_update().limit(1)
        )
        claimed = claim_next(second, get_settings())
        assert claimed is not None and claimed.id != locked.id
