"""Safe Kaiten API error types and mapping."""

from __future__ import annotations

import httpx


class KaitenError(Exception):
    """Base error for upstream Kaiten failures."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class KaitenAuthError(KaitenError):
    """Invalid or missing credentials."""


class KaitenPermissionError(KaitenError):
    """Authenticated but forbidden."""


class KaitenNotFoundError(KaitenError):
    """Requested resource was not found."""


class KaitenRateLimitError(KaitenError):
    """Upstream rate limit exceeded."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 429,
        retry_after: float | None = None,
        reset_at: float | None = None,
    ) -> None:
        super().__init__(message, status_code=status_code)
        self.retry_after = retry_after
        self.reset_at = reset_at


class KaitenValidationError(KaitenError):
    """Upstream rejected the request payload."""


def map_http_error(response: httpx.Response) -> KaitenError:
    """Translate Kaiten HTTP errors into concise MCP-safe exceptions."""
    status = response.status_code
    # The MCP SDK logs tool error messages. Upstream bodies can echo user data.
    if status in {401}:
        return KaitenAuthError("Invalid Kaiten API token.", status_code=status)
    if status in {402, 403}:
        return KaitenPermissionError(
            f"Kaiten denied this action ({status}).",
            status_code=status,
        )
    if status == 404:
        return KaitenNotFoundError("Kaiten resource not found.", status_code=status)
    if status == 429:
        retry_after_raw = response.headers.get("Retry-After")
        reset_raw = response.headers.get("X-RateLimit-Reset")
        retry_after: float | None = None
        reset_at: float | None = None
        if retry_after_raw:
            try:
                retry_after = float(retry_after_raw)
            except ValueError:
                retry_after = None
        if reset_raw:
            try:
                reset_at = float(reset_raw)
            except ValueError:
                reset_at = None
        return KaitenRateLimitError(
            "Kaiten rate limit exceeded. Retry shortly.",
            retry_after=retry_after,
            reset_at=reset_at,
        )
    if 400 <= status < 500:
        return KaitenValidationError(
            f"Invalid Kaiten request ({status}). Check the supplied fields.", status_code=status
        )
    return KaitenError(f"Kaiten server error ({status}).", status_code=status)
