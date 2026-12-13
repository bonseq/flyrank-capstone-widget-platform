from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Job, RateBucket, Submission, Tenant, User, Widget
from app.schemas import WidgetCreate


def test_default_widget_copy_and_openapi_are_english(client, auth):
    widgets = client.get("/api/widgets", headers=auth()).json()["items"]
    assert widgets[0]["title"] == "Find your next home"
    assert widgets[0]["button_text"] == "Send enquiry"
    assert widgets[0]["fields"][0]["label"] == "Name"
    schema = client.get("/openapi.json").json()
    assert schema["paths"]["/api/auth/login"]["post"]["tags"] == ["Authentication"]
    assert "public lead capture" in schema["info"]["description"]
    assert (
        WidgetCreate(title="Contact", fields=[{"name": "name", "label": "Name"}]).button_text
        == "Send"
    )


def test_api_errors_shown_by_the_widget_are_english(client, auth):
    widget = client.get("/api/widgets", headers=auth()).json()["items"][0]
    response = client.post(
        f"/public/widgets/{widget['public_id']}/submissions",
        headers={"Idempotency-Key": str(uuid4())},
        json={"data": {}},
    )
    assert response.status_code == 422
    assert response.json()["error"]["message"] == "Please complete the name field"
    assert client.get("/api/widgets").json()["error"]["message"] == "Invalid or expired credentials"


def test_english_demo_migration_preserves_ids_custom_copy_and_lead_history(engine):
    config = Config("alembic.ini")
    config.attributes["database_url"] = engine.url.render_as_string(hide_password=False)
    command.downgrade(config, "0002")
    try:
        with Session(engine, expire_on_commit=False) as session:
            tenant = Tenant(slug="demo-a", name="Inmobiliaria A")
            session.add(tenant)
            session.flush()
            translated = Widget(
                tenant_id=tenant.id,
                title="Contacto de Inmobiliaria A",
                kind="contact",
                button_text="Enviar",
                fields=[{"name": "name", "label": "Nombre", "type": "text"}],
                display_options={},
            )
            custom = Widget(
                tenant_id=tenant.id,
                title="Customer campaign",
                kind="contact",
                button_text="Custom action",
                fields=[{"name": "name", "label": "Custom label", "type": "text"}],
                display_options={},
            )
            session.add_all([translated, custom])
            session.flush()
            lead = Submission(
                tenant_id=tenant.id, widget_id=translated.id, data={"name": "Original"}
            )
            session.add(lead)
            session.commit()
            widget_id, public_id, lead_id, custom_id = (
                translated.id,
                translated.public_id,
                lead.id,
                custom.id,
            )
        command.upgrade(config, "head")
        with Session(engine) as session:
            widget = session.get(Widget, widget_id)
            assert widget.public_id == public_id
            assert widget.title == "Find your next home"
            assert widget.fields[0]["label"] == "Name"
            assert widget.button_text == "Send enquiry"
            assert session.get(Submission, lead_id).data == {"name": "Original"}
            assert session.get(Widget, custom_id).fields[0]["label"] == "Custom label"
            assert (
                session.scalar(select(Tenant.name).where(Tenant.id == widget.tenant_id))
                == "Property Agency A"
            )
    finally:
        with engine.begin() as connection:
            for model in (Job, Submission, RateBucket, Widget, User, Tenant):
                connection.execute(delete(model))
        command.upgrade(config, "head")
