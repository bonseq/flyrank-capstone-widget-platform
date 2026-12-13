from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import select

from app.core.config import Settings, get_settings
from app.core.security import create_access_token
from app.models import User
from tests.conftest import PASSWORDS


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("get", "/api/auth/me", None),
        ("get", "/api/widgets", None),
        ("post", "/api/widgets", {}),
        ("get", f"/api/widgets/{uuid4()}", None),
        ("patch", f"/api/widgets/{uuid4()}", {"title": "changed"}),
        ("delete", f"/api/widgets/{uuid4()}", None),
    ],
)
def test_private_endpoints_require_authentication(client, method, path, body):
    response = client.request(method, path, **({"json": body} if body is not None else {}))
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_and_me_do_not_expose_passwords(client, auth):
    response = client.get("/api/auth/me", headers=auth())
    assert response.status_code == 200
    assert response.json()["email"] == "admin.a@example.com"
    assert set(response.json()) == {"id", "tenant_id", "email"}


def test_wrong_credentials_have_same_generic_error(client):
    responses = [
        client.post("/api/auth/login", json={"email": email, "password": "wrong-password"})
        for email in ["admin.a@example.com", "missing@example.com"]
    ]
    assert [r.status_code for r in responses] == [401, 401]
    assert responses[0].json() == responses[1].json()


def test_login_normalizes_email(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "ADMIN.A@EXAMPLE.COM", "password": PASSWORDS["DEMO_PASSWORD_A"]},
    )
    assert response.status_code == 200
    assert response.json()["expires_in"] == get_settings().access_token_minutes * 60


@pytest.mark.parametrize(
    "scenario", ["expired", "signature", "issuer", "audience", "missing_exp", "bad_sub"]
)
def test_invalid_tokens_are_rejected(client, session, scenario):
    user = session.scalar(select(User).where(User.email == "admin.a@example.com"))
    settings = get_settings()
    payload = {
        "sub": str(user.id),
        "iat": datetime.now(UTC),
        "exp": datetime.now(UTC) + timedelta(minutes=5),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    secret = settings.jwt_secret.get_secret_value()
    if scenario == "expired":
        payload["exp"] = datetime.now(UTC) - timedelta(seconds=5)
    elif scenario == "signature":
        secret = "another-test-secret-that-is-long-enough"
    elif scenario == "issuer":
        payload["iss"] = "other-service"
    elif scenario == "audience":
        payload["aud"] = "other-client"
    elif scenario == "missing_exp":
        del payload["exp"]
    elif scenario == "bad_sub":
        payload["sub"] = "not-a-uuid"
    token = jwt.encode(payload, secret, algorithm="HS256")
    response = client.get("/api/widgets", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_inactive_user_loses_access_immediately(client, session, auth):
    headers = auth()
    user = session.scalar(select(User).where(User.email == "admin.a@example.com"))
    user.is_active = False
    session.commit()
    assert client.get("/api/widgets", headers=headers).status_code == 401
    assert (
        client.post(
            "/api/auth/login",
            json={"email": user.email, "password": PASSWORDS["DEMO_PASSWORD_A"]},
        ).status_code
        == 401
    )


def test_token_for_deleted_or_unknown_user_is_rejected(client):
    token = create_access_token(uuid4())
    assert (
        client.get("/api/widgets", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    )


def test_validation_error_does_not_echo_login_password(client):
    secret = "password-must-not-be-returned"
    response = client.post("/api/auth/login", json={"email": "invalid", "password": secret})
    assert response.status_code == 422
    assert secret not in response.text
    assert "input" not in response.json()["error"]["details"][0]


@pytest.mark.parametrize("secret", ["short", "GENERATE_JWT_SECRET" + "x" * 40])
def test_secret_must_be_configured(secret):
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Settings(_env_file=None, jwt_secret=secret)
