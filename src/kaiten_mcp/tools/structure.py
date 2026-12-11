"""Discovery MCP tools for spaces, boards, columns, lanes, and card types."""

from __future__ import annotations

from typing import Any, cast

from mcp.server import MCPServer
from mcp.server.mcpserver import Context

from kaiten_mcp import api
from kaiten_mcp.presentation import (
    clamp_limit,
    paginated,
    summarize_board_structure,
    summarize_card_type,
    summarize_column,
    summarize_lane,
)
from kaiten_mcp.tool_models import BoardStructureResult, CardTypePage, NamedList
from kaiten_mcp.tools._common import READ_ONLY_ANNOTATIONS, with_client


def register(mcp: MCPServer) -> None:
    @mcp.tool(
        name="list_spaces",
        description="List spaces (id, title) for discovering board targets.",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def list_spaces(ctx: Context) -> NamedList:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            spaces = await api.structure.list_spaces(client)
            items = [{"id": space.id, "title": space.title} for space in spaces]
            return {"items": items, "count": len(items)}

        return cast(
            NamedList,
            await with_client(
                ctx,
                "list_spaces",
                _run,
                arguments={},
                output_items_fn=lambda result: int(result.get("count", 0)),
            ),
        )

    @mcp.tool(
        name="list_boards",
        description="List boards in a space (id, title, space_id).",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def list_boards(space_id: int, ctx: Context) -> NamedList:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            boards = await api.structure.list_boards(client, space_id)
            items = [
                {"id": board.id, "title": board.title, "space_id": board.space_id or space_id}
                for board in boards
            ]
            return {"space_id": space_id, "items": items, "count": len(items)}

        return cast(
            NamedList,
            await with_client(
                ctx,
                "list_boards",
                _run,
                arguments={"space_id": space_id},
                input_items=1,
                output_items_fn=lambda result: int(result.get("count", 0)),
            ),
        )

    @mcp.tool(
        name="get_board_structure",
        description="Get board metadata, columns, and lanes in one call.",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def get_board_structure(board_id: int, ctx: Context) -> BoardStructureResult:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            board = await api.structure.get_board(client, board_id)
            return summarize_board_structure(board)

        return cast(
            BoardStructureResult,
            await with_client(
                ctx,
                "get_board_structure",
                _run,
                arguments={"board_id": board_id},
                input_items=1,
                output_items_fn=lambda result: (
                    len(result.get("columns", [])) + len(result.get("lanes", []))
                ),
            ),
        )

    @mcp.tool(
        name="list_columns",
        description="List columns on a board (id, title, type, order).",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def list_columns(board_id: int, ctx: Context) -> NamedList:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            columns = await api.structure.list_columns(client, board_id)
            items = [summarize_column(column, board_id=board_id) for column in columns]
            return {"board_id": board_id, "items": items, "count": len(items)}

        return cast(
            NamedList,
            await with_client(
                ctx,
                "list_columns",
                _run,
                arguments={"board_id": board_id},
                input_items=1,
                output_items_fn=lambda result: int(result.get("count", 0)),
            ),
        )

    @mcp.tool(
        name="list_lanes",
        description="List lanes on a board (id, title, order).",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def list_lanes(board_id: int, ctx: Context) -> NamedList:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            del settings
            lanes = await api.structure.list_lanes(client, board_id)
            items = [summarize_lane(lane, board_id=board_id) for lane in lanes]
            return {"board_id": board_id, "items": items, "count": len(items)}

        return cast(
            NamedList,
            await with_client(
                ctx,
                "list_lanes",
                _run,
                arguments={"board_id": board_id},
                input_items=1,
                output_items_fn=lambda result: int(result.get("count", 0)),
            ),
        )

    @mcp.tool(
        name="list_card_types",
        description="List available card types (id, name, letter, color).",
        annotations=READ_ONLY_ANNOTATIONS,
    )
    async def list_card_types(
        ctx: Context,
        offset: int = 0,
        limit: int | None = None,
    ) -> CardTypePage:
        async def _run(client: api.KaitenClient, settings: Any) -> dict[str, Any]:
            page_size = clamp_limit(limit, settings)
            card_types = await api.structure.list_card_types(
                client,
                offset=max(offset, 0),
                limit=page_size,
            )
            items = [summarize_card_type(ct) for ct in card_types]
            return paginated(
                items,
                offset=max(offset, 0),
                limit=page_size,
                requested_limit=page_size,
            )

        return cast(
            CardTypePage,
            await with_client(
                ctx,
                "list_card_types",
                _run,
                arguments={"offset": offset, "limit": limit},
                output_items_fn=lambda result: int(result.get("count", 0)),
            ),
        )
