from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Job, Submission


def conditions(tenant_id, widget_id, start=None, end=None):
    clauses = [Submission.tenant_id == tenant_id, Submission.widget_id == widget_id]
    if start:
        clauses.append(Submission.created_at >= start)
    if end:
        clauses.append(Submission.created_at < end)
    return clauses


def list_submissions(session: Session, tenant_id, widget_id, limit, offset, start=None, end=None):
    clauses = conditions(tenant_id, widget_id, start, end)
    items = session.scalars(
        select(Submission)
        .where(*clauses)
        .order_by(Submission.created_at.desc(), Submission.id)
        .limit(limit)
        .offset(offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(Submission).where(*clauses))
    return items, total


def stats(session: Session, tenant_id, widget_id, start=None, end=None):
    clauses = conditions(tenant_id, widget_id, start, end)
    country = func.coalesce(Submission.geo["country_code"].as_string(), "unknown")
    day = func.date(func.timezone("UTC", Submission.created_at))
    countries = session.execute(
        select(country, func.count()).where(*clauses).group_by(country).order_by(country)
    ).all()
    days = session.execute(
        select(day, func.count()).where(*clauses).group_by(day).order_by(day)
    ).all()
    jobs = session.execute(
        select(Job.status, func.count())
        .join(
            Submission,
            (Job.submission_id == Submission.id) & (Job.tenant_id == Submission.tenant_id),
        )
        .where(*clauses, Job.tenant_id == tenant_id)
        .group_by(Job.status)
    ).all()
    return {
        "total": sum(count for _, count in countries),
        "by_country": [{"country_code": code, "count": count} for code, count in countries],
        "by_day": [{"date": date.isoformat(), "count": count} for date, count in days],
        "notifications": {status: count for status, count in jobs},
    }
