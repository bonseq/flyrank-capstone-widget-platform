from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Submission, Widget


def test_widget_crud_persists_and_deletes(client, auth, widget_body):
    headers = auth()
    created = client.post("/api/widgets", headers=headers, json=widget_body)
    assert created.status_code == 201
    widget = created.json()
    path = f"/api/widgets/{widget['id']}"
    assert created.headers["location"] == path
    assert widget["public_id"] != widget["id"]
    assert client.get(path, headers=headers).json()["title"] == widget_body["title"]
    changed = client.patch(
        path, headers=headers, json={"title": "Nuevo título", "is_active": False}
    )
    assert changed.status_code == 200
    assert changed.json()["title"] == "Nuevo título"
    assert changed.json()["is_active"] is False
    assert client.get(path, headers=headers).json()["title"] == "Nuevo título"
    deleted = client.delete(path, headers=headers)
    assert deleted.status_code == 204 and deleted.content == b""
    assert client.get(path, headers=headers).status_code == 404


def test_new_session_reads_saved_widget(client, auth, widget_body, session):
    response = client.post("/api/widgets", headers=auth(), json=widget_body)
    assert response.status_code == 201
    from uuid import UUID

    with Session(bind=session.connection(), join_transaction_mode="create_savepoint") as reader:
        saved = reader.get(Widget, UUID(response.json()["id"]))
        assert saved.title == widget_body["title"]
        assert saved.fields[0]["name"] == "email"


def test_tenant_cannot_read_update_delete_or_list_foreign_widget(client, auth, widget_body):
    owner = auth("a")
    stranger = auth("b")
    created = client.post("/api/widgets", headers=owner, json=widget_body).json()
    path = f"/api/widgets/{created['id']}"
    assert client.get(path, headers=stranger).status_code == 404
    assert client.patch(path, headers=stranger, json={"title": "stolen"}).status_code == 404
    assert client.delete(path, headers=stranger).status_code == 404
    listed = client.get("/api/widgets", headers=stranger).json()
    assert created["id"] not in {w["id"] for w in listed["items"]}
    assert all(w["tenant_id"] != created["tenant_id"] for w in listed["items"])
    assert client.get(path, headers=owner).json()["title"] == widget_body["title"]


def test_cannot_choose_or_change_tenant(client, auth, widget_body):
    headers = auth()
    foreign_tenant = client.get("/api/auth/me", headers=auth("b")).json()["tenant_id"]
    response = client.post(
        "/api/widgets", headers=headers, json={**widget_body, "tenant_id": foreign_tenant}
    )
    assert response.status_code == 422
    created = client.post("/api/widgets", headers=headers, json=widget_body).json()
    assert (
        client.patch(
            f"/api/widgets/{created['id']}", headers=headers, json={"tenant_id": foreign_tenant}
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "change",
    [
        {"title": "   "},
        {"title": "x" * 121},
        {"kind": "arbitrary-code"},
        {"fields": []},
        {"fields": [{"name": "x", "label": "X"}, {"name": "x", "label": "Duplicate"}]},
        {"fields": [{"name": "<script>", "label": "X"}]},
        {"fields": [{"name": "email", "label": "X", "type": "script"}]},
        {"fields": [{"name": "email", "label": "X", "required": "false"}]},
        {"fields": [{"name": "honeypot", "label": "Reserved"}]},
        {"display_options": {"theme": "custom-js"}},
        {"unknown": "value"},
    ],
)
def test_invalid_widget_configuration_is_rejected(client, auth, widget_body, change):
    response = client.post("/api/widgets", headers=auth(), json={**widget_body, **change})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize("body", [{}, {"title": None}, {"fields": None}, {"is_active": "false"}])
def test_invalid_patch_is_rejected_without_changes(client, auth, body):
    headers = auth()
    widget = client.get("/api/widgets", headers=headers).json()["items"][0]
    path = f"/api/widgets/{widget['id']}"
    assert client.patch(path, headers=headers, json=body).status_code == 422
    assert client.get(path, headers=headers).json() == widget


def test_pagination_and_query_limits(client, auth, widget_body):
    headers = auth()
    client.post("/api/widgets", headers=headers, json=widget_body)
    first = client.get("/api/widgets?limit=1&offset=0", headers=headers).json()
    second = client.get("/api/widgets?limit=1&offset=1", headers=headers).json()
    assert first["total"] == second["total"] == 2
    assert first["items"][0]["id"] != second["items"][0]["id"]
    assert client.get("/api/widgets?limit=101", headers=headers).status_code == 422
    assert client.get("/api/widgets?offset=-1", headers=headers).status_code == 422


def test_missing_and_foreign_widget_have_same_response(client, auth):
    headers = auth("a")
    foreign = client.get("/api/widgets", headers=auth("b")).json()["items"][0]["id"]
    assert (
        client.get(f"/api/widgets/{foreign}", headers=headers).json()
        == client.get(f"/api/widgets/{uuid4()}", headers=headers).json()
    )


def test_widget_with_leads_is_preserved_and_can_be_deactivated(client, auth, session):
    headers = auth()
    widget = session.scalar(
        select(Widget).where(
            Widget.tenant_id == client.get("/api/auth/me", headers=headers).json()["tenant_id"]
        )
    )
    session.add(
        Submission(
            tenant_id=widget.tenant_id, widget_id=widget.id, data={"email": "lead@example.com"}
        )
    )
    session.commit()
    path = f"/api/widgets/{widget.id}"
    assert client.delete(path, headers=headers).status_code == 409
    assert client.get(path, headers=headers).status_code == 200
    assert client.patch(path, headers=headers, json={"is_active": False}).status_code == 200
