from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def by_email(session: Session, email: str) -> User | None:
    return session.scalar(select(User).where(User.email == email.lower()))
