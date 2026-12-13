from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StrictBool,
    StrictStr,
    StringConstraints,
    field_validator,
    model_validator,
)

Title = Annotated[
    str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=120)
]
Description = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, max_length=1000)]
ButtonText = Annotated[
    str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=60)
]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(InputModel):
    email: EmailStr = Field(max_length=254)
    password: str = Field(strict=True, min_length=1, max_length=1024)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    tenant_id: UUID
    email: str


class FieldDefinition(InputModel):
    name: str = Field(strict=True, pattern=r"^[a-z][a-z0-9_]{0,39}$")
    label: str = Field(strict=True, min_length=1, max_length=100)
    type: Literal["text", "email", "textarea"] = "text"
    required: StrictBool = True
    max_length: int = Field(default=254, strict=True, ge=1, le=4000)

    @field_validator("label")
    @classmethod
    def nonblank_label(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("The field label must not be empty")
        return value

    @field_validator("name")
    @classmethod
    def reserved_names(cls, value: str) -> str:
        if value in {"honeypot", "idempotency_key"}:
            raise ValueError("This name is reserved for form controls")
        return value


class DisplayOptions(InputModel):
    placement: Literal["inline", "popover"] = "inline"
    theme: Literal["light", "dark"] = "light"


class WidgetCreate(InputModel):
    kind: Literal["signup", "contact"] = "signup"
    title: Title
    description: Description = ""
    button_text: ButtonText = "Send"
    fields: list[FieldDefinition] = Field(min_length=1, max_length=20)
    display_options: DisplayOptions = Field(default_factory=DisplayOptions)
    is_active: StrictBool = True

    @field_validator("fields")
    @classmethod
    def unique_fields(cls, value: list[FieldDefinition]) -> list[FieldDefinition]:
        if len({field.name for field in value}) != len(value):
            raise ValueError("Field names must be unique")
        return value


class WidgetUpdate(InputModel):
    kind: Literal["signup", "contact"] | None = None
    title: Title | None = None
    description: Description | None = None
    button_text: ButtonText | None = None
    fields: list[FieldDefinition] | None = Field(default=None, min_length=1, max_length=20)
    display_options: DisplayOptions | None = None
    is_active: StrictBool | None = None

    @model_validator(mode="before")
    @classmethod
    def nonempty_nonnull_patch(cls, value):
        if isinstance(value, dict) and (not value or any(v is None for v in value.values())):
            raise ValueError("Provide at least one property. Null values are not allowed.")
        return value

    @field_validator("fields")
    @classmethod
    def unique_fields(cls, value):
        return WidgetCreate.unique_fields(value) if value is not None else value


class WidgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    public_id: UUID
    tenant_id: UUID
    kind: str
    title: str
    description: str
    button_text: str
    fields: list[FieldDefinition]
    display_options: DisplayOptions
    is_active: bool
    created_at: datetime
    updated_at: datetime


class WidgetPage(BaseModel):
    items: list[WidgetResponse]
    total: int
    limit: int
    offset: int


class SubmissionInput(InputModel):
    data: dict[str, StrictStr] = Field(max_length=20)
    honeypot: str = Field(default="", strict=True, max_length=200)


class SubmissionAccepted(BaseModel):
    id: UUID
    status: Literal["accepted"] = "accepted"
    replayed: bool


class SubmissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    widget_id: UUID
    data: dict
    geo: dict | None
    created_at: datetime


class SubmissionPage(BaseModel):
    items: list[SubmissionResponse]
    total: int
    limit: int
    offset: int


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    submission_id: UUID
    status: str
    attempts: int
    max_attempts: int
    last_error: str | None
    available_at: datetime
    alerted_at: datetime | None
