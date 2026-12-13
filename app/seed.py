"""Idempotent local demo data. Passwords come exclusively from the environment."""

import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database import new_session
from app.models import Tenant, User, Widget
from app.schemas import FieldDefinition, WidgetCreate

DEMO_ACCOUNTS = (
    ("demo-a", "Property Agency A", "admin.a@example.com", "DEMO_PASSWORD_A"),
    ("demo-b", "Academy B", "admin.b@example.com", "DEMO_PASSWORD_B"),
)


def seed_demo(session: Session, passwords: dict[str, str]) -> None:
    """Only insert missing demo records; never reset existing passwords or widget edits."""
    for slug, name, email, env_name in DEMO_ACCOUNTS:
        tenant = session.scalar(select(Tenant).where(Tenant.slug == slug))
        if tenant is None:
            tenant = Tenant(name=name, slug=slug)
            session.add(tenant)
            session.flush()
        user = session.scalar(select(User).where(User.email == email))
        if user is not None and user.tenant_id != tenant.id:
            raise ValueError(f"The account {email} already belongs to another tenant")
        if user is None:
            password = passwords[env_name]
            if len(password) < 12 or password.startswith("GENERATE_"):
                raise ValueError(
                    f"{env_name} must be configured and contain at least 12 characters"
                )
            session.add(
                User(tenant_id=tenant.id, email=email, password_hash=hash_password(password))
            )
        widget = session.scalar(select(Widget).where(Widget.tenant_id == tenant.id).limit(1))
        if widget is None:
            data = WidgetCreate(
                title="Find your next home" if slug == "demo-a" else "Contact Academy B",
                button_text="Send enquiry",
                kind="contact",
                fields=[
                    FieldDefinition(name="name", label="Name", max_length=100),
                    FieldDefinition(name="email", label="Email", type="email"),
                ],
            )
            session.add(Widget(tenant_id=tenant.id, **data.model_dump(mode="json")))
    session.commit()


def main():
    # Loading settings reads .env, but does not inject its variables into os.environ.
    from dotenv import dotenv_values

    environment = {**dotenv_values(".env"), **os.environ}
    passwords = {}
    for _, _, _, env_name in DEMO_ACCOUNTS:
        if not environment.get(env_name):
            raise SystemExit(f"Missing {env_name}; run python3 scripts/init_env.py")
        passwords[env_name] = environment[env_name]
    with new_session() as session:
        seed_demo(session, passwords)
    print("Seed complete: two tenants, two users and example widgets.")
    print("Users: admin.a@example.com and admin.b@example.com")
    print("Passwords: DEMO_PASSWORD_A and DEMO_PASSWORD_B in your local .env file.")


if __name__ == "__main__":
    main()
