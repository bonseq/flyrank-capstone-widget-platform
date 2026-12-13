from fastapi import APIRouter

from app.api.dependencies import CurrentUser, SessionDep, unauthorized
from app.core.config import get_settings
from app.core.security import create_access_token, dummy_hash, verify_password
from app.repositories.users import by_email
from app.schemas import LoginRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, session: SessionDep):
    user = by_email(session, str(data.email))
    valid_password = verify_password(data.password, user.password_hash if user else dummy_hash)
    if not user or not valid_password or not user.is_active:
        raise unauthorized()
    return TokenResponse(
        access_token=create_access_token(user.id),
        expires_in=get_settings().access_token_minutes * 60,
    )


@router.get("/me", response_model=UserResponse)
def me(user: CurrentUser):
    return user
