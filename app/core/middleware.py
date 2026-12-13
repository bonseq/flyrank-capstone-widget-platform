from starlette.datastructures import Headers
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

from app.core.config import get_settings


class BodyLimitMiddleware:
    """Buffer a bounded body before JSON parsing, including chunked requests."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PATCH", "PUT"}:
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        limit = get_settings().max_body_bytes

        async def reject(status, message):
            response = JSONResponse(
                {"error": {"code": f"http_{status}", "message": message}},
                status_code=status,
                headers={"Cache-Control": "no-store"},
            )
            await response(scope, receive, send)

        if headers.get("content-encoding", "identity") != "identity":
            return await reject(415, "Compressed request bodies are not supported")
        try:
            length = int(headers.get("content-length", "0"))
            if length < 0:
                raise ValueError
        except ValueError:
            return await reject(400, "Invalid Content-Length")
        if length > limit:
            return await reject(413, "The request body is too large")
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > limit:
                return await reject(413, "The request body is too large")
            if not message.get("more_body", False):
                break
        consumed = False

        async def replay():
            nonlocal consumed
            if not consumed:
                consumed = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


class PublicCORSMiddleware:
    """Only the anonymous widget surface is available cross-origin; never credentials."""

    def __init__(self, app):
        self.app = app
        self.cors = CORSMiddleware(
            app,
            allow_origins=["*"],
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type", "Idempotency-Key"],
            expose_headers=["Retry-After", "ETag", "Cache-Control"],
            max_age=600,
        )

    async def __call__(self, scope, receive, send):
        public = scope["type"] == "http" and scope["path"].startswith(("/public/", "/assets/"))
        await (self.cors if public else self.app)(scope, receive, send)
