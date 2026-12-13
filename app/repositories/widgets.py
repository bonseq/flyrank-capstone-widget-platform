from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Widget


def owned_widget(session: Session, tenant_id: UUID, widget_id: UUID) -> Widget | None:
    return session.scalar(
        select(Widget).where(Widget.id == widget_id, Widget.tenant_id == tenant_id)
    )


def list_owned(session: Session, tenant_id: UUID, limit: int, offset: int):
    query = select(Widget).where(Widget.tenant_id == tenant_id)
    items = session.scalars(
        query.order_by(Widget.created_at.desc(), Widget.id).limit(limit).offset(offset)
    ).all()
    total = session.scalar(
        select(func.count()).select_from(Widget).where(Widget.tenant_id == tenant_id)
    )
    return items, total
