"""Tool package registration helpers."""

from __future__ import annotations

from mcp.server import MCPServer

from kaiten_mcp.tools import blockers, cards, checklists, comments, structure, tags, users


def register_all(mcp: MCPServer) -> None:
    cards.register(mcp)
    comments.register(mcp)
    tags.register(mcp)
    structure.register(mcp)
    users.register(mcp)
    checklists.register(mcp)
    blockers.register(mcp)
