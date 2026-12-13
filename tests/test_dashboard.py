from datetime import UTC, datetime

from sqlalchemy import select

from app.models import Submission
from tests.test_public import public_widget, submit


def test_owner_can_list_read_filter_and_count_leads(client, auth, session):
    widget = public_widget(client, auth)
    result = submit(client, widget)
    base = f"/api/widgets/{widget['id']}"
    headers = auth()
    listing = client.get(base + "/submissions?limit=1", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["data"]["email"] == "ana@example.com"
    assert listing.headers["cache-control"] == "no-store"
    detail = client.get(base + "/submissions/" + result.json()["id"], headers=headers)
    assert detail.status_code == 200
    assert detail.json()["geo"]["simulated"] is True
    stats = client.get(base + "/stats", headers=headers).json()
    assert stats["total"] == 1
    assert stats["by_country"] == [{"country_code": "AR", "count": 1}]
    assert stats["notifications"] == {"pending": 1}
    jobs = client.get(base + "/jobs", headers=headers)
    assert jobs.json()[0]["status"] == "pending"
    assert jobs.json()[0]["attempts"] == 0
    lead = session.scalar(select(Submission))
    lead.created_at = datetime(2026, 1, 1, tzinfo=UTC)
    session.commit()
    query = {"start": "2026-01-01T00:00:00Z", "end": "2026-01-02T00:00:00Z"}
    assert client.get(base + "/stats", headers=headers, params=query).json()["by_day"] == [
        {"date": "2026-01-01", "count": 1}
    ]
    query["start"] = "2026-01-01T00:00:01Z"
    assert client.get(base + "/submissions", headers=headers, params=query).json()["total"] == 0


def test_other_tenant_cannot_access_lead_stats_jobs_or_snippet(client, auth):
    widget = public_widget(client, auth)
    result = submit(client, widget)
    for suffix in [
        "/submissions",
        "/submissions/" + result.json()["id"],
        "/stats",
        "/jobs",
        "/snippet",
    ]:
        response = client.get(f"/api/widgets/{widget['id']}" + suffix, headers=auth("b"))
        assert response.status_code == 404
    assert client.get(f"/api/widgets/{widget['id']}/submissions").status_code == 401


def test_dashboard_rejects_invalid_ranges_and_unbounded_pages(client, auth):
    widget = public_widget(client, auth)
    base = f"/api/widgets/{widget['id']}"
    headers = auth()
    assert (
        client.get(base + "/stats", headers=headers, params={"start": "2026-01-01"}).status_code
        == 422
    )
    assert (
        client.get(
            base + "/stats",
            headers=headers,
            params={
                "start": "2026-02-01T00:00:00Z",
                "end": "2026-01-01T00:00:00Z",
            },
        ).status_code
        == 422
    )
    assert client.get(base + "/submissions?limit=101", headers=headers).status_code == 422
    assert client.get(base + "/jobs?offset=-1", headers=headers).status_code == 422


def test_missing_geo_has_unknown_country_and_empty_stats_are_valid(client, auth, monkeypatch):
    from app.core.config import get_settings

    widget = public_widget(client, auth)
    base = f"/api/widgets/{widget['id']}"
    assert client.get(base + "/stats", headers=auth()).json()["total"] == 0
    monkeypatch.setenv("GEO_MOCK_A_DOWN", "true")
    monkeypatch.setenv("GEO_MOCK_B_DOWN", "true")
    get_settings.cache_clear()
    assert submit(client, widget).status_code == 201
    stats = client.get(base + "/stats", headers=auth()).json()
    assert stats["by_country"] == [{"country_code": "unknown", "count": 1}]
