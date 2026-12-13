"""Idempotent local demo data. Passwords come exclusively from the environment."""

import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database import new_session
from app.models import Tenant, User, Widget
from app.schemas import FieldDefinition, WidgetCreate

DEMO_ACCOUNTS = (
    ("demo-a", "Inmobiliaria A", "admin.a@example.com", "DEMO_PASSWORD_A"),
    ("demo-b", "Academia B", "admin.b@example.com", "DEMO_PASSWORD_B"),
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
            raise ValueError(f"La cuenta {email} ya pertenece a otro cliente")
        if user is None:
            password = passwords[env_name]
            if len(password) < 12 or password.startswith("GENERATE_"):
                raise ValueError(
                    f"{env_name} debe tener al menos 12 caracteres y estar configurado"
                )
            session.add(
                User(tenant_id=tenant.id, email=email, password_hash=hash_password(password))
            )
        widget = session.scalar(select(Widget).where(Widget.tenant_id == tenant.id).limit(1))
        if widget is None:
            data = WidgetCreate(
                title=f"Contacto de {name}",
                kind="contact",
                fields=[
                    FieldDefinition(name="name", label="Nombre", max_length=100),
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
            raise SystemExit(f"Falta {env_name}; ejecutá python3 scripts/init_env.py")
        passwords[env_name] = environment[env_name]
    with new_session() as session:
        seed_demo(session, passwords)
    print("Seed completo: dos clientes, dos usuarios y widgets de ejemplo.")
    print("Usuarios: admin.a@example.com y admin.b@example.com")
    print("Contraseñas: DEMO_PASSWORD_A y DEMO_PASSWORD_B en tu .env local.")


if __name__ == "__main__":
    main()
