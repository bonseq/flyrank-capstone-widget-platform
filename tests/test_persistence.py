import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.security import verify_password
from app.models import Job, Submission, Tenant, User, Widget
from app.seed import seed_demo
from tests.conftest import PASSWORDS


def test_seed_is_repeatable_and_passwords_are_hashed(session):
    seed_demo(session, PASSWORDS)
    counts = [
        session.scalar(select(func.count()).select_from(model)) for model in [Tenant, User, Widget]
    ]
    assert counts == [2, 2, 2]
    user = session.scalar(select(User).where(User.email == "admin.a@example.com"))
    original_hash = user.password_hash
    assert original_hash.startswith("$argon2id$")
    assert verify_password(PASSWORDS["DEMO_PASSWORD_A"], original_hash)
    seed_demo(session, {key: "another-valid-password" for key in PASSWORDS})
    session.refresh(user)
    assert user.password_hash == original_hash
    assert [
        session.scalar(select(func.count()).select_from(model)) for model in [Tenant, User, Widget]
    ] == counts


def test_database_rejects_submission_assigned_to_wrong_tenant(session, demo):
    widgets = session.scalars(select(Widget).order_by(Widget.id)).all()
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(Submission(tenant_id=widgets[1].tenant_id, widget_id=widgets[0].id, data={}))
        session.flush()


def test_database_rejects_job_assigned_to_wrong_tenant(session, demo):
    widgets = session.scalars(select(Widget).order_by(Widget.id)).all()
    submission = Submission(tenant_id=widgets[0].tenant_id, widget_id=widgets[0].id, data={})
    session.add(submission)
    session.flush()
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(Job(tenant_id=widgets[1].tenant_id, submission_id=submission.id))
        session.flush()


def test_database_enforces_widget_scoped_idempotency(session, demo):
    widgets = session.scalars(select(Widget).order_by(Widget.id)).all()
    for widget in widgets:
        session.add(
            Submission(
                tenant_id=widget.tenant_id, widget_id=widget.id, data={}, idempotency_key="same-key"
            )
        )
    session.flush()  # The same key is valid for different widgets.
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(
            Submission(
                tenant_id=widgets[0].tenant_id,
                widget_id=widgets[0].id,
                data={},
                idempotency_key="same-key",
            )
        )
        session.flush()


def test_health_checks_real_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "stage": 2}
