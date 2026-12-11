"""MCPServer application factory."""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Literal

from mcp.server import CacheHint, MCPServer
from mcp.server.caching import CacheableMethod
from mcp.types import Tool
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from kaiten_mcp import __version__
from kaiten_mcp.api.client import create_http_client
from kaiten_mcp.config import Settings, get_settings
from kaiten_mcp.logging_utils import configure_logging, get_logger, log_event
from kaiten_mcp.tools import register_all
from kaiten_mcp.tools._common import ServerLifespanState

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

_PUBLIC_CACHE_HINT = CacheHint(ttl_ms=300_000, scope="public")
_DISCOVERY_CACHE_HINTS: dict[CacheableMethod, CacheHint] = {
    "server/discover": _PUBLIC_CACHE_HINT,
    "tools/list": _PUBLIC_CACHE_HINT,
    "prompts/list": _PUBLIC_CACHE_HINT,
    "resources/list": _PUBLIC_CACHE_HINT,
    "resources/templates/list": _PUBLIC_CACHE_HINT,
}


def _log_level(value: str) -> LogLevel:
    normalized = value.upper()
    allowed: dict[str, LogLevel] = {
        "DEBUG": "DEBUG",
        "INFO": "INFO",
        "WARNING": "WARNING",
        "ERROR": "ERROR",
        "CRITICAL": "CRITICAL",
    }
    return allowed.get(normalized, "INFO")


def _build_lifespan(
    cfg: Settings,
) -> Callable[[MCPServer[ServerLifespanState]], AbstractAsyncContextManager[ServerLifespanState]]:
    @asynccontextmanager
    async def _lifespan(
        _server: MCPServer[ServerLifespanState],
    ) -> AsyncGenerator[ServerLifespanState]:
        async with create_http_client(cfg) as http_client:
            yield ServerLifespanState(http_client=http_client, settings=cfg)

    return _lifespan


class KaitenServer(MCPServer[ServerLifespanState]):
    """Stable tool catalog sorted deterministically by tool name."""

    async def list_tools(self) -> list[Tool]:
        tools = await super().list_tools()
        return sorted(tools, key=lambda tool: tool.name)


def create_server(settings: Settings | None = None) -> KaitenServer:
    cfg = settings or get_settings()
    configure_logging(level=cfg.log_level, fmt=cfg.log_format)
    logger = get_logger("server")
    origin = cfg.company_origin.removeprefix("https://").removeprefix("http://")
    mcp = KaitenServer(
        name="kaiten-mcp",
        title="Kaiten",
        description=(
            "Compact Kaiten spaces, boards, tasks, checklists, "
            "members, blockers, comments, and tags."
        ),
        instructions=(
            f"Kaiten task MCP for {origin}. "
            "Discover spaces/boards/columns/lanes first, then create/update/move tasks. "
            "Responses are compact by default; request descriptions explicitly."
        ),
        website_url="https://github.com/evvfebruary/kaiten-mcp",
        version=__version__,
        log_level=_log_level(cfg.log_level),
        lifespan=_build_lifespan(cfg),
        cache_hints=_DISCOVERY_CACHE_HINTS,
    )
    register_all(mcp)
    log_event(
        logger,
        logging.INFO,
        "server_created",
        version=__version__,
        company_origin=cfg.company_origin,
        streamable_http_path="/mcp",
        healthz_path="/healthz",
    )

    @mcp.custom_route("/healthz", methods=["GET"])
    async def healthz(_request: Request) -> Response:
        return JSONResponse({"status": "ok", "version": __version__})

    return mcp


# Lazy module-level server for `mcp run` style launches.
# Avoids requiring instance env vars at import time (e.g. during test collection).
_mcp: KaitenServer | None = None


def __getattr__(name: str) -> KaitenServer:
    global _mcp
    if name == "mcp":
        if _mcp is None:
            _mcp = create_server()
        return _mcp
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
