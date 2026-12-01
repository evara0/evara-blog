"""Collect successful page responses and same-origin browser events."""

import asyncio
from contextlib import asynccontextmanager
from hashlib import sha256
from ipaddress import ip_address
import json
import logging
import re
import secrets
import time
from typing import Literal
from uuid import uuid4

from fastapi import Request, Response
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.analytics_store import Activity, AnalyticsWriter, PageView, configured_database

logger = logging.getLogger(__name__)
COOKIE = "evara_visitor"
OPAQUE_ID = re.compile(r"[0-9a-f]{32}")
BOT = re.compile(r"bot|crawler|spider|slurp|headless|curl/|wget/|preview|facebookexternalhit", re.I)
PAGE_NAMES = {
    "home", "now", "me", "projects", "blog", "records", "articles", "article",
    "markdown_article", "record_media", "media_review",
}
MAX_BODY = 2_048


def milliseconds() -> int:
    return time.time_ns() // 1_000_000


def browser_cookie(request: Request) -> str | None:
    value = request.cookies.get(COOKIE, "")
    return value if OPAQUE_ID.fullmatch(value) else None


def client_ip(request: Request) -> str | None:
    # Uvicorn has already resolved any trusted forwarding chain.
    if request.client is None:
        return None
    try:
        return str(ip_address(request.client.host))
    except ValueError:
        return None


def media_source_id(record) -> str:
    identity = json.dumps([record.category, record.title, record.date, record.source_url])
    return sha256(identity.encode()).hexdigest()


@asynccontextmanager
async def analytics_lifespan(app):
    writer = None
    try:
        database = configured_database()
        if database is not None:
            writer = AnalyticsWriter(database)
    except (OSError, ValueError, RuntimeError) as error:
        logger.error("Analytics unavailable (%s)", type(error).__name__)
    app.state.analytics_writer = writer
    try:
        yield
    finally:
        app.state.analytics_writer = None
        if writer is not None:
            await asyncio.to_thread(writer.close)


class AnalyticsRoute(APIRoute):
    def get_route_handler(self):
        handle = super().get_route_handler()
        if self.name not in PAGE_NAMES:
            return handle

        async def collect(request: Request) -> Response:
            response = await handle(request)
            writer = getattr(request.app.state, "analytics_writer", None)
            if writer is None or request.method != "GET" or response.status_code != 200:
                return response
            if response.headers.get("content-type", "").partition(";")[0] != "text/html":
                return response
            if any(
                value in {"prefetch", "prerender"}
                for header in ("purpose", "sec-purpose", "x-purpose")
                for value in re.split(r"[;,\s]+", request.headers.get(header, "").lower())
            ):
                return response

            cookie = browser_cookie(request)
            view = PageView(
                id=uuid4().hex, token=secrets.token_hex(32), at_ms=milliseconds(),
                path=self.path.format_map(request.path_params), browser_id=cookie or uuid4().hex,
                is_confirmed=cookie is not None, is_bot=bool(BOT.search(request.headers.get("user-agent", ""))),
                allowed_content=getattr(response, "analytics_content", {}), ip=client_ip(request),
            )
            if not writer.submit(view):
                return response
            if cookie is None:
                response.set_cookie(
                    COOKIE, view.browser_id, max_age=365 * 86400, httponly=True, samesite="lax",
                    secure=request.url.scheme == "https",
                )
            script = (
                f'<script defer src="{request.url_for("static", path="analytics.js").path}" '
                f'data-view="{view.id}" data-token="{view.token}" '
                f'data-endpoint="{request.url_for("analytics_event").path}"></script>'
            ).encode()
            response.body = response.body.replace(b"</head>", script + b"\n</head>", 1)
            response.headers["content-length"] = str(len(response.body))
            return response

        return collect


class BrowserEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: str = Field(pattern=r"^[0-9a-f]{32}$")
    view_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    token: str = Field(pattern=r"^[0-9a-f]{64}$")
    kind: Literal["content_open", "content_click", "visible_time"]
    content_id: str | None = Field(default=None, pattern=r"^[a-z0-9-]{1,256}$")
    visible_ms: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def check_event_fields(self):
        if self.kind == "visible_time":
            if self.visible_ms is None or self.content_id is not None:
                raise ValueError("expected only visible_ms")
        elif self.content_id is None or self.visible_ms is not None:
            raise ValueError("expected only content_id")
        return self


async def analytics_event(request: Request) -> Response:
    origin = request.headers.get("origin")
    expected_origin = f"{request.url.scheme}://{request.url.netloc}"
    if origin != expected_origin or request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
        return Response(status_code=403)
    writer = getattr(request.app.state, "analytics_writer", None)
    if writer is None:
        return Response(status_code=503)

    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > MAX_BODY:
            return Response(status_code=413)
        payload.extend(chunk)
    try:
        event = BrowserEvent.model_validate_json(payload)
    except ValidationError:
        return Response(status_code=422)

    accepted = writer.submit(Activity(
        id=f"{event.view_id}:{event.id}", view_id=event.view_id, token=event.token, at_ms=milliseconds(),
        kind=event.kind, content_id=event.content_id, visible_ms=event.visible_ms,
        browser_id=browser_cookie(request), ip=client_ip(request),
    ))
    return Response(status_code=202 if accepted else 503)
