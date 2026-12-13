from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Widget
from app.repositories import widgets as repository
from app.schemas import WidgetCreate, WidgetUpdate


class WidgetNotFound(Exception):
    pass


class WidgetHasSubmissions(Exception):
    pass


def get_owned(session: Session, tenant_id: UUID, widget_id: UUID) -> Widget:
    widget = repository.owned_widget(session, tenant_id, widget_id)
    if widget is None:
        raise WidgetNotFound
    return widget


def create(session: Session, tenant_id: UUID, data: WidgetCreate) -> Widget:
    widget = Widget(tenant_id=tenant_id, **data.model_dump(mode="json"))
    session.add(widget)
    session.commit()
    session.refresh(widget)
    return widget


def update(session: Session, tenant_id: UUID, widget_id: UUID, data: WidgetUpdate) -> Widget:
    widget = get_owned(session, tenant_id, widget_id)
    for name, value in data.model_dump(mode="json", exclude_unset=True).items():
        setattr(widget, name, value)
    session.commit()
    session.refresh(widget)
    return widget


def delete(session: Session, tenant_id: UUID, widget_id: UUID) -> None:
    widget = get_owned(session, tenant_id, widget_id)
    session.delete(widget)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        # A widget with captured leads must be deactivated, preserving its history.
        raise WidgetHasSubmissions from exc
