"""Checklist and checklist-item MCP tools."""

from __future__ import annotations

from typing import Annotated, Any, cast

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field, PositiveFloat, PositiveInt

from kaiten_mcp import api
from kaiten_mcp.presentation import summarize_checklist, summarize_checklist_item
from kaiten_mcp.tool_models import (
    ChecklistItemMutation,
    ChecklistItemRemoved,
    ChecklistRemoved,
    ChecklistResult,
)
from kaiten_mcp.tools._common import (
    CREATE_ANNOTATIONS,
    READ_ONLY_ANNOTATIONS,
    REMOVE_ANNOTATIONS,
    UPDATE_ANNOTATIONS,
    with_client,
)


def register(mcp: MCPServer) -> None:
    @mcp.tool(
        name="get_checklist",
        description="Get a task checklist and its active items.",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def get_checklist(
        card_id: PositiveInt, checklist_id: PositiveInt, ctx: Context
    ) -> ChecklistResult:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            checklist = await api.checklists.get_checklist(client, card_id, checklist_id)
            return summarize_checklist(checklist, card_id=card_id)

        return cast(
            ChecklistResult,
            await with_client(
                ctx,
                "get_checklist",
                _run,
                arguments={"card_id": card_id, "checklist_id": checklist_id},
                input_items=1,
                output_items_fn=lambda result: int(result.get("items_total", 0)),
            ),
        )

    @mcp.tool(
        name="create_checklist",
        description="Create a checklist on a task.",
        annotations=CREATE_ANNOTATIONS,
    )
    async def create_checklist(
        card_id: PositiveInt,
        name: Annotated[str, Field(max_length=1024)],
        ctx: Context,
        sort_order: PositiveFloat | None = None,
    ) -> ChecklistResult:
        clean_name = name.strip()
        if not clean_name:
            raise ToolError("Checklist name must not be empty.")

        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            checklist = await api.checklists.create_checklist(
                client,
                card_id,
                clean_name,
                sort_order=sort_order,
            )
            return summarize_checklist(checklist, card_id=card_id)

        return cast(
            ChecklistResult,
            await with_client(
                ctx,
                "create_checklist",
                _run,
                arguments={"card_id": card_id, "name": clean_name, "sort_order": sort_order},
                input_items=1,
            ),
        )

    @mcp.tool(
        name="remove_checklist",
        description="Delete a checklist from a task.",
        annotations=REMOVE_ANNOTATIONS,
    )
    async def remove_checklist(
        card_id: PositiveInt,
        checklist_id: PositiveInt,
        ctx: Context,
    ) -> ChecklistRemoved:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            result = await api.checklists.remove_checklist(client, card_id, checklist_id)
            return {
                "card_id": card_id,
                "removed_checklist_id": int(result.get("id", checklist_id)),
            }

        return cast(
            ChecklistRemoved,
            await with_client(
                ctx,
                "remove_checklist",
                _run,
                arguments={"card_id": card_id, "checklist_id": checklist_id},
                input_items=1,
            ),
        )

    @mcp.tool(
        name="add_checklist_item",
        description="Add an item to a task checklist.",
        annotations=CREATE_ANNOTATIONS,
    )
    async def add_checklist_item(
        card_id: PositiveInt,
        checklist_id: PositiveInt,
        text: Annotated[str, Field(max_length=4096)],
        ctx: Context,
        checked: bool | None = None,
        due_date: str | None = None,
        responsible_id: PositiveInt | None = None,
        sort_order: PositiveFloat | None = None,
    ) -> ChecklistItemMutation:
        clean_text = text.strip()
        if not clean_text:
            raise ToolError("Checklist item text must not be empty.")

        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            item = await api.checklists.add_checklist_item(
                client,
                card_id,
                checklist_id,
                clean_text,
                checked=checked,
                due_date=due_date,
                responsible_id=responsible_id,
                sort_order=sort_order,
            )
            return {
                "card_id": card_id,
                "checklist_id": checklist_id,
                "item": summarize_checklist_item(item),
            }

        return cast(
            ChecklistItemMutation,
            await with_client(
                ctx,
                "add_checklist_item",
                _run,
                arguments={
                    "card_id": card_id,
                    "checklist_id": checklist_id,
                    "text_chars": len(clean_text),
                    "checked": checked,
                },
                input_items=1,
            ),
        )

    @mcp.tool(
        name="update_checklist_item",
        description="Update or check/uncheck an item in a task checklist.",
        annotations=UPDATE_ANNOTATIONS,
    )
    async def update_checklist_item(
        card_id: PositiveInt,
        checklist_id: PositiveInt,
        item_id: PositiveInt,
        ctx: Context,
        text: Annotated[str, Field(max_length=4096)] | None = None,
        checked: bool | None = None,
        due_date: str | None = None,
        responsible_id: PositiveInt | None = None,
        sort_order: PositiveFloat | None = None,
    ) -> ChecklistItemMutation:
        if text is not None:
            text = text.strip()
            if not text:
                raise ToolError("Checklist item text must not be empty.")
        payload: dict[str, Any] = {
            "text": text,
            "checked": checked,
            "due_date": due_date,
            "responsible_id": responsible_id,
            "sort_order": sort_order,
        }
        clean = {key: value for key, value in payload.items() if value is not None}
        if not clean:
            raise ToolError("update_checklist_item requires at least one field to change.")

        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            item = await api.checklists.update_checklist_item(
                client,
                card_id,
                checklist_id,
                item_id,
                clean,
            )
            return {
                "card_id": card_id,
                "checklist_id": checklist_id,
                "item": summarize_checklist_item(item),
            }

        return cast(
            ChecklistItemMutation,
            await with_client(
                ctx,
                "update_checklist_item",
                _run,
                arguments={
                    "card_id": card_id,
                    "checklist_id": checklist_id,
                    "item_id": item_id,
                    **clean,
                },
                input_items=1,
            ),
        )

    @mcp.tool(
        name="remove_checklist_item",
        description="Delete an item from a task checklist.",
        annotations=REMOVE_ANNOTATIONS,
    )
    async def remove_checklist_item(
        card_id: PositiveInt,
        checklist_id: PositiveInt,
        item_id: PositiveInt,
        ctx: Context,
    ) -> ChecklistItemRemoved:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            result = await api.checklists.remove_checklist_item(
                client,
                card_id,
                checklist_id,
                item_id,
            )
            return {
                "card_id": card_id,
                "checklist_id": checklist_id,
                "removed_item_id": int(result.get("id", item_id)),
            }

        return cast(
            ChecklistItemRemoved,
            await with_client(
                ctx,
                "remove_checklist_item",
                _run,
                arguments={
                    "card_id": card_id,
                    "checklist_id": checklist_id,
                    "item_id": item_id,
                },
                input_items=1,
            ),
        )
