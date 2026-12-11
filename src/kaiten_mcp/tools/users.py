"""User and card-member MCP tools."""

from __future__ import annotations

from typing import Annotated, Any, cast

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from pydantic import Field, PositiveInt

from kaiten_mcp import api
from kaiten_mcp.presentation import clamp_limit, paginated, summarize_member, summarize_user
from kaiten_mcp.tool_models import (
    MemberAdded,
    MemberList,
    MemberRemoved,
    ResponsibleSet,
    UserPage,
    UserResult,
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
        name="get_current_user",
        description="Get the authenticated Kaiten user (id, full_name, username, email).",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def get_current_user(ctx: Context) -> UserResult:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            user = await api.users.get_current_user(client)
            return summarize_user(user)

        return cast(
            UserResult,
            await with_client(ctx, "get_current_user", _run, arguments={}),
        )

    @mcp.tool(
        name="list_users",
        description="List Kaiten users by query or comma-separated IDs (paginated, compact).",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def list_users(
        ctx: Context,
        query: str | None = None,
        ids: Annotated[str, Field(pattern=r"^[1-9][0-9]*(,[1-9][0-9]*)*$")] | None = None,
        include_inactive: bool | None = None,
        offset: int = 0,
        limit: int | None = None,
    ) -> UserPage:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            page_size = clamp_limit(limit, settings)
            users = await api.users.list_users(
                client,
                query=query,
                ids=ids,
                include_inactive=include_inactive,
                offset=max(offset, 0),
                limit=page_size,
            )
            items = [summarize_user(user) for user in users]
            return paginated(
                items,
                offset=max(offset, 0),
                limit=page_size,
                requested_limit=page_size,
            )

        return cast(
            UserPage,
            await with_client(
                ctx,
                "list_users",
                _run,
                arguments={
                    "query": query,
                    "ids": ids,
                    "include_inactive": include_inactive,
                    "offset": offset,
                    "limit": limit,
                },
                output_items_fn=lambda result: int(result.get("count", 0)),
            ),
        )

    @mcp.tool(
        name="list_task_members",
        description="List members and responsible user assigned to a task.",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def list_task_members(card_id: PositiveInt, ctx: Context) -> MemberList:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            members = await api.users.list_card_members(client, card_id)
            items = [summarize_member(member) for member in members]
            return {"card_id": card_id, "items": items, "count": len(items)}

        return cast(
            MemberList,
            await with_client(
                ctx,
                "list_task_members",
                _run,
                arguments={"card_id": card_id},
                input_items=1,
                output_items_fn=lambda result: int(result.get("count", 0)),
            ),
        )

    @mcp.tool(
        name="add_task_member",
        description="Add a user as a member of a task.",
        annotations=CREATE_ANNOTATIONS,
    )
    async def add_task_member(
        card_id: PositiveInt, user_id: PositiveInt, ctx: Context
    ) -> MemberAdded:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            member = await api.users.add_card_member(client, card_id, user_id)
            return {"card_id": card_id, "member": summarize_member(member)}

        return cast(
            MemberAdded,
            await with_client(
                ctx,
                "add_task_member",
                _run,
                arguments={"card_id": card_id, "user_id": user_id},
                input_items=1,
            ),
        )

    @mcp.tool(
        name="set_task_responsible",
        description="Set the responsible user, adding them as a member if needed.",
        annotations=UPDATE_ANNOTATIONS,
    )
    async def set_task_responsible(
        card_id: PositiveInt, user_id: PositiveInt, ctx: Context
    ) -> ResponsibleSet:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            return await api.users.set_card_responsible(client, card_id, user_id)

        return cast(
            ResponsibleSet,
            await with_client(
                ctx,
                "set_task_responsible",
                _run,
                arguments={"card_id": card_id, "user_id": user_id},
                input_items=1,
            ),
        )

    @mcp.tool(
        name="remove_task_member",
        description="Remove a member or responsible user from a task.",
        annotations=REMOVE_ANNOTATIONS,
    )
    async def remove_task_member(
        card_id: PositiveInt, user_id: PositiveInt, ctx: Context
    ) -> MemberRemoved:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            result = await api.users.remove_card_member(client, card_id, user_id)
            return {"card_id": card_id, "removed_user_id": int(result.get("id", user_id))}

        return cast(
            MemberRemoved,
            await with_client(
                ctx,
                "remove_task_member",
                _run,
                arguments={"card_id": card_id, "user_id": user_id},
                input_items=1,
            ),
        )
