from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from app.api import auth, dashboard, public, widgets
from app.api.dependencies import SessionDep
from app.core.config import get_settings
from app.core.middleware import BodyLimitMiddleware, PublicCORSMiddleware
from app.services.widgets import WidgetHasSubmissions, WidgetNotFound


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings()  # Fail at startup if credentials are missing or placeholders.
    yield


app = FastAPI(
    title="FlyRank Widget Platform",
    version="0.2.0",
    description=(
        "Stages 1–6: embeddable widgets, public lead capture, notifications and dashboard APIs."
    ),
    lifespan=lifespan,
)
app.include_router(auth.router)
app.include_router(widgets.router)
app.include_router(public.router)
app.include_router(dashboard.router)
app.add_middleware(BodyLimitMiddleware)
app.add_middleware(PublicCORSMiddleware)


def error_response(status: int, code: str, message: str, **kwargs):
    return JSONResponse(
        status_code=status, content={"error": {"code": code, "message": message}}, **kwargs
    )


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return error_response(
        exc.status_code,
        f"http_{exc.status_code}",
        str(exc.detail),
        headers={"Cache-Control": "no-store", **(exc.headers or {})},
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Never echo raw input: a failed login body may contain a password.
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "validation_error",
                "message": "The request contains invalid data",
                "details": [
                    {"location": list(e["loc"]), "message": e["msg"], "type": e["type"]}
                    for e in exc.errors()
                ],
            }
        },
    )


@app.exception_handler(WidgetNotFound)
async def widget_missing(request: Request, exc: WidgetNotFound):
    return error_response(404, "widget_not_found", "Widget not found")


@app.exception_handler(WidgetHasSubmissions)
async def widget_in_use(request: Request, exc: WidgetHasSubmissions):
    return error_response(
        409,
        "widget_has_submissions",
        "This widget has leads. Deactivate it to preserve its history.",
    )


@app.get("/health", tags=["System"])
def health(session: SessionDep):
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return error_response(503, "database_unavailable", "Database unavailable")
    return {"status": "ok", "stage": 6}
