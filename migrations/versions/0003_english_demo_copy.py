"""Translate known demo defaults without replacing customer-authored content.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def translate(reverse=False):
    tenants = sa.table(
        "tenants",
        sa.column("id", sa.Uuid()),
        sa.column("slug", sa.String()),
        sa.column("name", sa.String()),
    )
    widgets = sa.table(
        "widgets",
        sa.column("id", sa.Uuid()),
        sa.column("tenant_id", sa.Uuid()),
        sa.column("title", sa.String()),
        sa.column("fields", JSONB()),
        sa.column("button_text", sa.String()),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    names = {"Inmobiliaria A": "Property Agency A", "Academia B": "Academy B"}
    titles = {
        "Contacto de Inmobiliaria A": "Find your next home",
        "Contacto de Academia B": "Contact Academy B",
        "Prueba de integración": "Integration smoke test",
    }
    labels = {"Nombre": "Name", "Mensaje": "Message"}
    buttons = {"Enviar": "Send enquiry"}
    if reverse:
        names, titles, labels, buttons = [
            {value: key for key, value in mapping.items()}
            for mapping in (names, titles, labels, buttons)
        ]
    connection = op.get_bind()
    demo_ids = connection.scalars(
        sa.select(tenants.c.id).where(tenants.c.slug.in_(["demo-a", "demo-b"]))
    ).all()
    for old, new in names.items():
        connection.execute(
            sa.update(tenants)
            .where(tenants.c.id.in_(demo_ids), tenants.c.name == old)
            .values(name=new)
        )
    rows = (
        connection.execute(
            sa.select(widgets).where(widgets.c.tenant_id.in_(demo_ids), widgets.c.title.in_(titles))
        )
        .mappings()
        .all()
    )
    for row in rows:
        fields = [
            {**field, "label": labels.get(field.get("label"), field.get("label"))}
            for field in row["fields"]
        ]
        connection.execute(
            sa.update(widgets)
            .where(widgets.c.id == row["id"])
            .values(
                title=titles[row["title"]],
                fields=fields,
                button_text=buttons.get(row["button_text"], row["button_text"]),
                updated_at=sa.func.now(),
            )
        )


def upgrade():
    translate()


def downgrade():
    translate(reverse=True)
