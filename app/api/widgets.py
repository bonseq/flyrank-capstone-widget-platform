from html import escape
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.api.dependencies import CurrentUser, SessionDep
from app.core.config import get_settings
from app.repositories.widgets import list_owned
from app.schemas import WidgetCreate, WidgetPage, WidgetResponse, WidgetUpdate
from app.services import widgets as service

router = APIRouter(prefix="/api/widgets", tags=["Widgets"])


@router.get("/{widget_id}/snippet")
def snippet(widget_id: UUID, session: SessionDep, user: CurrentUser):
    widget = service.get_owned(session, user.tenant_id, widget_id)
    src = f"{get_settings().public_base_url}/assets/widget.v2.js?id={widget.public_id}"
    return {"snippet": f'<script async src="{escape(src, quote=True)}"></script>'}


@router.post("", response_model=WidgetResponse, status_code=status.HTTP_201_CREATED)
def create_widget(data: WidgetCreate, response: Response, session: SessionDep, user: CurrentUser):
    widget = service.create(session, user.tenant_id, data)
    response.headers["Location"] = f"/api/widgets/{widget.id}"
    return widget


@router.get("", response_model=WidgetPage)
def list_widgets(
    session: SessionDep,
    user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = list_owned(session, user.tenant_id, limit, offset)
    return WidgetPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/{widget_id}", response_model=WidgetResponse)
def get_widget(widget_id: UUID, session: SessionDep, user: CurrentUser):
    return service.get_owned(session, user.tenant_id, widget_id)


@router.patch("/{widget_id}", response_model=WidgetResponse)
def update_widget(widget_id: UUID, data: WidgetUpdate, session: SessionDep, user: CurrentUser):
    return service.update(session, user.tenant_id, widget_id, data)


@router.delete("/{widget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_widget(widget_id: UUID, session: SessionDep, user: CurrentUser):
    service.delete(session, user.tenant_id, widget_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
