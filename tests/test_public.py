from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.models import Job, Submission

ORIGIN = "http://localhost:5500"


def public_widget(client, auth):
    return client.get("/api/widgets", headers=auth()).json()["items"][0]


def submit(client, widget, data=None, key=None, **kwargs):
    headers = {
        "Origin": ORIGIN,
        "Idempotency-Key": key or str(uuid4()),
        **kwargs.pop("headers", {}),
    }
    return client.post(
        f"/public/widgets/{widget['public_id']}/submissions",
        headers=headers,
        json=kwargs.pop("json", {"data": data or {"name": "Ana", "email": "ana@example.com"}}),
        **kwargs,
    )


def test_cross_origin_submission_is_persisted_with_one_job(client, auth, session):
    widget = public_widget(client, auth)
    result = submit(client, widget)
    assert result.status_code == 201
    assert result.headers["access-control-allow-origin"] == "*"
    assert "access-control-allow-credentials" not in result.headers
    assert result.json()["status"] == "accepted"
    assert session.scalar(select(func.count()).select_from(Submission)) == 1
    assert session.scalar(select(func.count()).select_from(Job)) == 1
    lead = session.scalar(select(Submission))
    assert str(lead.tenant_id) == widget["tenant_id"]
    assert lead.geo["provider"] == "a"


def test_cors_preflight_including_idempotency_header(client, auth):
    widget = public_widget(client, auth)
    response = client.options(
        f"/public/widgets/{widget['public_id']}/submissions",
        headers={
            "Origin": ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,idempotency-key",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "*"
    assert "idempotency-key" in response.headers["access-control-allow-headers"].lower()
    private = client.get("/api/widgets", headers={"Origin": ORIGIN})
    assert "access-control-allow-origin" not in private.headers


@pytest.mark.parametrize(
    "payload",
    [
        {"data": {"name": "Ana", "email": "invalid"}},
        {"data": {"email": "ana@example.com"}},
        {"data": {"name": "A" * 101, "email": "ana@example.com"}},
        {"data": {"name": "Ana", "email": "ana@example.com", "tenant_id": "fake"}},
        {"data": {"name": 123, "email": "ana@example.com"}},
        {"data": [], "tenant_id": "fake"},
    ],
)
def test_invalid_submission_is_rejected_without_lead_or_job(client, auth, session, payload):
    response = submit(client, public_widget(client, auth), json=payload)
    assert response.status_code == 422
    assert session.scalar(select(func.count()).select_from(Submission)) == 0
    assert session.scalar(select(func.count()).select_from(Job)) == 0


def test_malformed_and_oversized_payloads_have_json_errors_and_cors(client, auth):
    widget = public_widget(client, auth)
    url = f"/public/widgets/{widget['public_id']}/submissions"
    for body, expected in [("{broken", 422), ("x" * 40000, 413)]:
        result = client.post(
            url,
            content=body,
            headers={
                "Origin": ORIGIN,
                "Content-Type": "application/json",
                "Idempotency-Key": str(uuid4()),
            },
        )
        assert result.status_code == expected
        assert "error" in result.json()
        assert result.headers["access-control-allow-origin"] == "*"


def test_chunked_body_limit_without_content_length(client, auth):
    widget = public_widget(client, auth)

    def chunks():
        yield b'{"data":"'
        yield b"x" * 20000
        yield b"x" * 20000

    result = client.post(
        f"/public/widgets/{widget['public_id']}/submissions",
        content=chunks(),
        headers={"Content-Type": "application/json", "Origin": ORIGIN},
    )
    assert result.status_code == 413
    assert result.json()["error"]["code"] == "http_413"


def test_honeypot_blocks_spam_without_storing_it(client, auth, session):
    result = submit(
        client,
        public_widget(client, auth),
        json={"data": {"name": "Bot", "email": "bot@example.com"}, "honeypot": "filled"},
    )
    assert result.status_code == 400
    assert session.scalar(select(func.count()).select_from(Submission)) == 0


def test_rate_limit_ignores_spoofed_forwarded_ip_and_spares_other_widget(client, auth, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_REQUESTS", "2")
    get_settings.cache_clear()
    widget = public_widget(client, auth)
    assert submit(client, widget).status_code == 201
    assert submit(client, widget).status_code == 201
    result = submit(client, widget, headers={"X-Forwarded-For": "8.8.8.8"})
    assert result.status_code == 429
    assert int(result.headers["retry-after"]) > 0
    assert result.headers["access-control-allow-origin"] == "*"
    other = client.get("/api/widgets", headers=auth("b")).json()["items"][0]
    assert submit(client, other).status_code == 201
    assert client.get("/health").status_code == 200


def test_idempotent_retry_reuses_lead_and_job_but_changed_data_conflicts(client, auth, session):
    widget = public_widget(client, auth)
    key = str(uuid4())
    first = submit(client, widget, key=key)
    second = submit(client, widget, key=key)
    assert first.status_code == 201 and second.status_code == 200
    assert second.json()["replayed"] is True
    assert first.json()["id"] == second.json()["id"]
    changed = submit(client, widget, data={"name": "Otra", "email": "ana@example.com"}, key=key)
    assert changed.status_code == 409
    assert session.scalar(select(func.count()).select_from(Submission)) == 1
    assert session.scalar(select(func.count()).select_from(Job)) == 1


@pytest.mark.parametrize("key", [None, "short", "x" * 129, "invalid space key"])
def test_idempotency_key_is_required_and_bounded(client, auth, key):
    widget = public_widget(client, auth)
    headers = {} if key is None else {"Idempotency-Key": key}
    response = client.post(
        f"/public/widgets/{widget['public_id']}/submissions", headers=headers, json={"data": {}}
    )
    assert response.status_code == 422


def test_inactive_widget_rejects_config_and_submission(client, auth):
    widget = public_widget(client, auth)
    client.patch(f"/api/widgets/{widget['id']}", headers=auth(), json={"is_active": False})
    assert submit(client, widget).status_code == 404
    assert client.get(f"/public/widgets/{widget['public_id']}/config").status_code == 404


def test_config_is_minimal_cached_and_conditional_and_script_versioned(client, auth):
    widget = public_widget(client, auth)
    url = f"/public/widgets/{widget['public_id']}/config"
    config = client.get(url, headers={"Origin": ORIGIN})
    assert config.status_code == 200
    assert "max-age=30" in config.headers["cache-control"]
    assert not {"tenant_id", "id", "created_at"} & config.json().keys()
    assert len(config.content) < 8192
    unchanged = client.get(url, headers={"If-None-Match": config.headers["etag"]})
    assert unchanged.status_code == 304
    client.patch(f"/api/widgets/{widget['id']}", headers=auth(), json={"title": "Nueva versión"})
    assert client.get(url).headers["etag"] != config.headers["etag"]
    asset = client.get("/assets/widget.v2.js")
    assert asset.status_code == 200
    assert "immutable" in asset.headers["cache-control"]
    snippet = client.get(f"/api/widgets/{widget['id']}/snippet", headers=auth()).json()["snippet"]
    assert "/assets/widget.v2.js?id=" + widget["public_id"] in snippet


@pytest.mark.parametrize(
    ("a_down", "b_down", "provider"), [("true", "false", "b"), ("true", "true", None)]
)
def test_geo_failure_degrades_without_losing_lead(
    client, auth, session, monkeypatch, a_down, b_down, provider
):
    monkeypatch.setenv("GEO_MOCK_A_DOWN", a_down)
    monkeypatch.setenv("GEO_MOCK_B_DOWN", b_down)
    get_settings.cache_clear()
    response = submit(client, public_widget(client, auth))
    assert response.status_code == 201
    geo = session.scalar(select(Submission)).geo
    assert (geo["provider"] if geo else None) == provider


def test_notification_failure_never_runs_on_request_path(client, auth, session, monkeypatch):
    monkeypatch.setenv("NOTIFICATION_MODE", "fail")
    get_settings.cache_clear()
    response = submit(client, public_widget(client, auth))
    assert response.status_code == 201
    job = session.scalar(select(Job))
    assert job.status == "pending" and job.attempts == 0


def test_other_ip_can_submit_to_same_widget_after_abusive_ip_is_limited(client, auth, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    monkeypatch.setenv("RATE_LIMIT_REQUESTS", "1")
    get_settings.cache_clear()
    widget = public_widget(client, auth)
    assert submit(client, widget).status_code == 201
    assert submit(client, widget).status_code == 429
    with TestClient(app, client=("198.51.100.10", 50000)) as legitimate:
        assert submit(legitimate, widget).status_code == 201


def test_outbox_constraint_failure_rolls_back_the_lead(client, auth, session):
    from sqlalchemy.exc import IntegrityError

    from app.services.geo import GeoEnricher
    from app.services.submissions import active_widget, capture

    widget = public_widget(client, auth)
    from uuid import UUID

    settings = get_settings().model_copy(update={"job_max_attempts": 0})
    with pytest.raises(IntegrityError):
        capture(
            session,
            active_widget(session, UUID(widget["public_id"])),
            {"name": "Ana", "email": "ana@example.com"},
            str(uuid4()),
            "127.0.0.1",
            GeoEnricher(settings),
            settings,
        )
    session.rollback()
    assert session.scalar(select(func.count()).select_from(Submission)) == 0
    assert session.scalar(select(func.count()).select_from(Job)) == 0


def test_fixed_window_rate_limit_recovers_after_window_expires(session, demo):
    from fastapi import HTTPException

    from app.models import Widget
    from app.services.rate_limit import check_rate

    widget = session.scalar(select(Widget).limit(1))
    settings = get_settings().model_copy(update={"rate_limit_requests": 1})
    check_rate(session, widget.id, "same-ip", settings, now=120)
    with pytest.raises(HTTPException) as error:
        check_rate(session, widget.id, "same-ip", settings, now=121)
    assert error.value.status_code == 429
    check_rate(session, widget.id, "same-ip", settings, now=181)
