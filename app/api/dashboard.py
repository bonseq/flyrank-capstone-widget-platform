from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select

from app.api.dependencies import CurrentUser, SessionDep
from app.models import Job, Submission
from app.repositories import dashboard
from app.schemas import JobResponse, SubmissionPage, SubmissionResponse
from app.services.widgets import get_owned

router = APIRouter(prefix="/api/widgets", tags=["Leads and statistics"])


def date_range(start: datetime | None = None, end: datetime | None = None):
    if any(value is not None and value.utcoffset() is None for value in (start, end)):
        raise HTTPException(422, "Dates must include a time zone")
    if start and end and start >= end:
        raise HTTPException(422, "start must be earlier than end")
    return start, end


Dates = Annotated[tuple, Depends(date_range)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


@router.get("/{widget_id}/submissions", response_model=SubmissionPage)
def submissions(
    widget_id: UUID,
    dates: Dates,
    session: SessionDep,
    user: CurrentUser,
    response: Response,
    limit: Limit = 20,
    offset: Offset = 0,
):
    get_owned(session, user.tenant_id, widget_id)
    response.headers["Cache-Control"] = "no-store"
    items, total = dashboard.list_submissions(
        session, user.tenant_id, widget_id, limit, offset, *dates
    )
    return SubmissionPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/{widget_id}/submissions/{submission_id}", response_model=SubmissionResponse)
def submission(
    widget_id: UUID, submission_id: UUID, session: SessionDep, user: CurrentUser, response: Response
):
    get_owned(session, user.tenant_id, widget_id)
    item = session.scalar(
        select(Submission).where(
            Submission.id == submission_id,
            Submission.widget_id == widget_id,
            Submission.tenant_id == user.tenant_id,
        )
    )
    if item is None:
        raise HTTPException(404, "Lead not found")
    response.headers["Cache-Control"] = "no-store"
    return item


@router.get("/{widget_id}/stats")
def statistics(
    widget_id: UUID, dates: Dates, session: SessionDep, user: CurrentUser, response: Response
):
    get_owned(session, user.tenant_id, widget_id)
    response.headers["Cache-Control"] = "no-store"
    return dashboard.stats(session, user.tenant_id, widget_id, *dates)


@router.get("/{widget_id}/jobs", response_model=list[JobResponse])
def jobs(
    widget_id: UUID,
    session: SessionDep,
    user: CurrentUser,
    response: Response,
    limit: Limit = 20,
    offset: Offset = 0,
):
    get_owned(session, user.tenant_id, widget_id)
    response.headers["Cache-Control"] = "no-store"
    return session.scalars(
        select(Job)
        .join(
            Submission,
            (Job.submission_id == Submission.id) & (Job.tenant_id == Submission.tenant_id),
        )
        .where(
            Submission.widget_id == widget_id,
            Submission.tenant_id == user.tenant_id,
            Job.tenant_id == user.tenant_id,
        )
        .order_by(Job.created_at.desc(), Job.id)
        .limit(limit)
        .offset(offset)
    ).all()
