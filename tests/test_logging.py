"""Logging helpers tests."""

from __future__ import annotations

import json
import logging

from kaiten_mcp.logging_utils import (
    StructuredFormatter,
    configure_logging,
    redact,
    summarize_payload,
    token_fingerprint,
)


def test_redact_secrets_and_bearer() -> None:
    payload = {
        "Authorization": "Bearer super-secret-token",
        "token": "abc",
        "title": "ok",
        "nested": {"access_token": "xyz", "id": 1},
    }
    redacted = redact(payload)
    assert redacted["Authorization"] == "[REDACTED]"
    assert redacted["token"] == "[REDACTED]"
    assert redacted["nested"]["access_token"] == "[REDACTED]"
    assert redacted["title"] == "ok"
    assert "Bearer [REDACTED]" in redact("Authorization: Bearer super-secret-token")


def test_summarize_payload_structure() -> None:
    summary = summarize_payload(
        {
            "items": [{"id": 1, "title": "A"}, {"id": 2, "title": "B"}],
            "count": 2,
            "has_more": False,
        }
    )
    assert summary["type"] == "object"
    assert summary["count"] == 2
    assert summary["items"]["item_count"] == 2
    assert summary["items"]["preview"][0]["id"] == 1


def test_json_formatter_emits_structured_data() -> None:
    configure_logging(level="INFO", fmt="json", force=True)
    record = logging.LogRecord(
        name="kaiten_mcp.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="tool_success",
        args=(),
        exc_info=None,
    )
    record.structured = {"tool": "list_spaces", "token": "len=4:…oken"}
    line = StructuredFormatter().format(record)
    payload = json.loads(line)
    assert payload["message"] == "tool_success"
    assert payload["data"]["tool"] == "list_spaces"
    assert "1234" not in token_fingerprint("abcd1234")


async def test_default_logs_do_not_include_user_content_or_tokens(monkeypatch, capsys):
    import respx
    from mcp import Client

    from kaiten_mcp.server import create_server

    api_token = "mock-unique-Zx9Q"
    monkeypatch.setenv("KAITEN_API_TOKEN", api_token)
    configure_logging(level="INFO", fmt="json", force=True)
    try:
        base = "https://test-tenant.kaiten.ru/api/v1"
        with respx.mock() as upstream:
            upstream.get(base + "/cards").respond(200, json=[{"id": 1, "title": "private-title"}])
            upstream.patch(base + "/cards/1").respond(400, json={"message": "private-description"})
            upstream.post(base + "/cards/1/checklists/2/items").respond(
                200, json={"id": 3, "text": "private-item"}
            )
            async with Client(create_server()) as client:
                assert not (
                    await client.call_tool("list_tasks", {"query": "private-query"})
                ).is_error
                assert (
                    await client.call_tool(
                        "update_task", {"card_id": 1, "description": "private-description"}
                    )
                ).is_error
                assert not (
                    await client.call_tool(
                        "add_checklist_item",
                        {"card_id": 1, "checklist_id": 2, "text": "private-item"},
                    )
                ).is_error
        logs = capsys.readouterr().err
        assert "tool_success" in logs and "tool_error" in logs
        assert "private-" not in logs
        assert api_token[-4:] not in logs
    finally:
        configure_logging(level="WARNING", force=True)
