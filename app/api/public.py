import hashlib
import json
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse

from app.api.dependencies import SessionDep
from app.core.config import get_settings
from app.schemas import SubmissionAccepted, SubmissionInput
from app.services.geo import GeoEnricher, get_geo_enricher
from app.services.rate_limit import check_rate
from app.services.submissions import active_widget, capture

router = APIRouter(tags=["Public widget"])
static = Path(__file__).resolve().parents[1] / "static"


@router.get("/assets/widget.v2.js")
def widget_script():
    return FileResponse(
        static / "widget.v2.js",
        media_type="application/javascript",
        headers={
            "Cache-Control": "public, max-age=31536000, immutable",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/assets/widget.v1.js", include_in_schema=False)
def legacy_widget_script():
    return FileResponse(
        static / "widget.v1.js",
        media_type="application/javascript",
        headers={
            "Cache-Control": "public, max-age=31536000, immutable",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/public/widgets/{public_id}/config")
def widget_config(public_id: UUID, request: Request, response: Response, session: SessionDep):
    widget = active_widget(session, public_id)
    payload = {
        name: getattr(widget, name)
        for name in (
            "title",
            "description",
            "button_text",
            "fields",
            "display_options",
        )
    }
    payload["public_id"] = str(widget.public_id)
    etag = '"' + hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest() + '"'
    headers = {"Cache-Control": "public, max-age=30", "ETag": etag}
    if request.headers.get("if-none-match") in {etag, "*"}:
        return Response(status_code=304, headers=headers)
    response.headers.update(headers)
    return payload


@router.post(
    "/public/widgets/{public_id}/submissions", response_model=SubmissionAccepted, status_code=201
)
def submit(
    public_id: UUID,
    body: SubmissionInput,
    request: Request,
    response: Response,
    session: SessionDep,
    idempotency_key: Annotated[str, Header(pattern=r"^[a-zA-Z0-9._:-]{8,128}$")],
    geo: Annotated[GeoEnricher, Depends(get_geo_enricher)],
):
    settings = get_settings()
    widget = active_widget(session, public_id)
    ip = request.client.host if request.client else "unknown"
    check_rate(session, widget.id, ip, settings)
    if body.honeypot.strip():
        raise HTTPException(400, "The form submission could not be accepted")
    submission, replayed = capture(session, widget, body.data, idempotency_key, ip, geo, settings)
    response.status_code = 200 if replayed else 201
    response.headers["Cache-Control"] = "no-store"
    return SubmissionAccepted(id=submission.id, replayed=replayed)
