"""Validated application settings."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from functools import lru_cache
from typing import Annotated, Self
from urllib.parse import urlsplit

from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field, HttpUrl, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_WORKSPACE_SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


class Settings(BaseSettings):
    """Runtime configuration for the Kaiten MCP server."""

    model_config = SettingsConfigDict(
        env_prefix="KAITEN_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    workspace_slug: str | None = Field(
        default=None,
        description=(
            "Kaiten workspace slug used to build https://{slug}.kaiten.ru/api/v1. "
            "Required unless KAITEN_BASE_URL is set."
        ),
    )
    base_url: HttpUrl | None = Field(
        default=None,
        description=(
            "Explicit Kaiten REST API root override (custom/on-prem domains). "
            "When set, takes precedence over KAITEN_WORKSPACE_SLUG. "
            "Prefer /api/v1 over /api/latest."
        ),
    )
    host: str = Field(default="127.0.0.1", description="Streamable HTTP bind host.")
    port: int = Field(default=8000, ge=1, le=65535, description="Streamable HTTP bind port.")
    log_level: str = Field(default="INFO", description="Application log level.")
    log_format: str = Field(
        default="text",
        description="Log format: text (human) or json (structured one-line events).",
    )
    log_bodies: bool = Field(
        default=False,
        description="Include compact redacted request/result previews in logs.",
    )
    enable_metrics: bool = Field(
        default=False,
        description="Emit opt-in payload metrics without logging secrets or bodies.",
    )
    request_timeout_seconds: float = Field(default=30.0, gt=0)
    max_retries: int = Field(default=3, ge=0, le=8)
    default_page_size: int = Field(default=20, ge=1, le=100)
    max_page_size: int = Field(default=100, ge=1, le=100)
    max_description_chars: int = Field(default=4_000, ge=256, le=32_768)
    max_comment_chars: int = Field(default=2_000, ge=128, le=4_096)
    max_list_item_title_chars: int = Field(default=160, ge=32, le=512)
    allowed_hosts: Annotated[list[str], NoDecode] = Field(
        default_factory=list,
        description="Allowed Host header patterns for Streamable HTTP DNS-rebinding protection.",
    )
    allowed_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=list,
        description="Allowed Origin header patterns for Streamable HTTP DNS-rebinding protection.",
    )

    @field_validator("allowed_hosts", "allowed_origins", mode="before")
    @classmethod
    def parse_header_allowlist(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            # A bracketed IPv6 host can also start a comma-separated list.
            if stripped.startswith("[") and not re.match(r"^\[[0-9a-fA-F.]*:", stripped):
                parsed = json.loads(stripped)
                if not isinstance(parsed, list) or not all(
                    isinstance(item, str) for item in parsed
                ):
                    raise ValueError("Allowlist JSON value must be an array of strings.")
                return [item.strip() for item in parsed if item.strip()]
            return [item.strip() for item in stripped.split(",") if item.strip()]
        if isinstance(value, Sequence) and not isinstance(value, bytes | bytearray):
            if not all(isinstance(item, str) for item in value):
                raise ValueError("Allowlist sequence entries must be strings.")
            return [item.strip() for item in value if item.strip()]
        raise ValueError("Allowlist must be a comma-separated string, JSON array, or list.")

    @field_validator("workspace_slug", mode="before")
    @classmethod
    def normalize_workspace_slug(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return None
            return stripped.lower()
        return value

    @field_validator("workspace_slug")
    @classmethod
    def validate_workspace_slug(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not _WORKSPACE_SLUG_RE.fullmatch(value):
            raise ValueError(
                "KAITEN_WORKSPACE_SLUG must be a DNS-safe label: "
                "1-63 chars, lowercase letters/digits/hyphens, "
                "and must not start or end with a hyphen."
            )
        return value

    @model_validator(mode="after")
    def validate_allowlists(self) -> Self:
        if self.allowed_origins and not self.allowed_hosts:
            raise ValueError("KAITEN_ALLOWED_ORIGINS requires KAITEN_ALLOWED_HOSTS.")
        for is_origin, entries in ((False, self.allowed_hosts), (True, self.allowed_origins)):
            for entry in entries:
                # The SDK supports exact matches and a wildcard port suffix.
                value = entry.removesuffix(":*")
                parsed = urlsplit(value if is_origin else "//" + value)
                if (
                    not parsed.hostname
                    or (is_origin and parsed.scheme not in {"http", "https"})
                    or parsed.username is not None
                    or parsed.path
                    or any(c in value for c in "*?#\\")
                    or any(c.isspace() for c in value)
                    or value.endswith(":")
                    or parsed.port == 0
                    or (entry.endswith(":*") and parsed.port is not None)
                ):
                    raise ValueError("Expected a Host or HTTP Origin with an optional port or :*.")
        return self

    @model_validator(mode="after")
    def resolve_base_url(self) -> Self:
        if self.base_url is not None:
            return self
        if self.workspace_slug:
            # Mutate in place — model_copy is not supported from __init__ validators.
            object.__setattr__(
                self,
                "base_url",
                HttpUrl(f"https://{self.workspace_slug}.kaiten.ru/api/v1"),
            )
            return self
        raise ValueError(
            "Configure a Kaiten instance: set KAITEN_WORKSPACE_SLUG "
            "(e.g. 'acme' for https://acme.kaiten.ru) or KAITEN_BASE_URL "
            "for a custom API root."
        )

    @property
    def api_root(self) -> str:
        if self.base_url is None:  # pragma: no cover - guarded by resolve_base_url
            raise RuntimeError("KAITEN_BASE_URL is not configured")
        return str(self.base_url).rstrip("/")

    @property
    def company_origin(self) -> str:
        # https://acme.kaiten.ru/api/v1 -> https://acme.kaiten.ru
        root = self.api_root
        marker = "/api/"
        idx = root.find(marker)
        if idx == -1:
            return root
        return root[:idx]

    def build_transport_security(self) -> TransportSecuritySettings | None:
        if not self.allowed_hosts and not self.allowed_origins:
            return None
        return TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=list(self.allowed_hosts),
            allowed_origins=list(self.allowed_origins),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
