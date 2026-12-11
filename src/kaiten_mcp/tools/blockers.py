"""Card blocker MCP tools."""

from __future__ import annotations

from typing import Annotated, Any, cast

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field, PositiveInt

from kaiten_mcp import api
from kaiten_mcp.presentation import summarize_blocker
from kaiten_mcp.tool_models import BlockerList, BlockerRemoved, BlockerResult
from kaiten_mcp.tools._common import (
    CREATE_ANNOTATIONS,
    READ_ONLY_ANNOTATIONS,
    REMOVE_ANNOTATIONS,
    with_client,
)


def register(mcp: MCPServer) -> None:
    @mcp.tool(
        name="list_task_blockers",
        description="List blockers recorded on a task.",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def list_task_blockers(card_id: PositiveInt, ctx: Context) -> BlockerList:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            blockers = await api.blockers.list_card_blockers(client, card_id)
            items = [summarize_blocker(blocker) for blocker in blockers]
            return {"card_id": card_id, "items": items, "count": len(items)}

        return cast(
            BlockerList,
            await with_client(
                ctx,
                "list_task_blockers",
                _run,
                arguments={"card_id": card_id},
                input_items=1,
                output_items_fn=lambda result: int(result.get("count", 0)),
            ),
        )

    @mcp.tool(
        name="add_task_blocker",
        description="Block a task by text reason and/or blocking card ID.",
        annotations=CREATE_ANNOTATIONS,
    )
    async def add_task_blocker(
        card_id: PositiveInt,
        ctx: Context,
        reason: Annotated[str, Field(max_length=4096)] | None = None,
        blocker_card_id: PositiveInt | None = None,
    ) -> BlockerResult:
        clean_reason = reason.strip() if reason is not None else None
        if not clean_reason and blocker_card_id is None:
            raise ToolError("add_task_blocker requires a non-empty reason or blocker_card_id.")

        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            blocker = await api.blockers.add_card_blocker(
                client,
                card_id,
                reason=clean_reason or None,
                blocker_card_id=blocker_card_id,
            )
            return summarize_blocker(blocker)

        return cast(
            BlockerResult,
            await with_client(
                ctx,
                "add_task_blocker",
                _run,
                arguments={
                    "card_id": card_id,
                    "reason": clean_reason,
                    "blocker_card_id": blocker_card_id,
                },
                input_items=1,
            ),
        )

    @mcp.tool(
        name="remove_task_blocker",
        description="Release/remove a blocker from a task.",
        annotations=REMOVE_ANNOTATIONS,
    )
    async def remove_task_blocker(
        card_id: PositiveInt,
        blocker_id: PositiveInt,
        ctx: Context,
    ) -> BlockerRemoved:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            result = await api.blockers.remove_card_blocker(client, card_id, blocker_id)
            payload: dict[str, Any] = {
                "card_id": card_id,
                "removed_blocker_id": int(result.get("id", blocker_id)),
            }
            if "released" in result:
                payload["released"] = bool(result["released"])
            return payload

        return cast(
            BlockerRemoved,
            await with_client(
                ctx,
                "remove_task_blocker",
                _run,
                arguments={"card_id": card_id, "blocker_id": blocker_id},
                input_items=1,
            ),
        )
