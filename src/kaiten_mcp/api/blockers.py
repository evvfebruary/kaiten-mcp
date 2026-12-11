"""Card blocker endpoint adapters."""

from __future__ import annotations

from typing import Any

from kaiten_mcp.api.client import KaitenClient
from kaiten_mcp.api.models import Blocker


async def list_card_blockers(client: KaitenClient, card_id: int) -> list[Blocker]:
    data = await client.get_all(f"/cards/{card_id}/blockers")
    if data is None:
        return []
    if not isinstance(data, list):
        raise TypeError("Expected blocker list from Kaiten.")
    return [Blocker.model_validate(item) for item in data]


async def add_card_blocker(
    client: KaitenClient,
    card_id: int,
    *,
    reason: str | None = None,
    blocker_card_id: int | None = None,
) -> Blocker:
    payload: dict[str, Any] = {}
    if reason is not None:
        payload["reason"] = reason
    if blocker_card_id is not None:
        payload["blocker_card_id"] = blocker_card_id
    if not payload:
        raise ValueError("add_card_blocker requires reason or blocker_card_id.")
    data = await client.post(f"/cards/{card_id}/blockers", json=payload)
    if not isinstance(data, dict):
        raise TypeError("Expected blocker object from Kaiten.")
    return Blocker.model_validate(data)


async def remove_card_blocker(
    client: KaitenClient, card_id: int, blocker_id: int
) -> dict[str, Any]:
    data = await client.delete(f"/cards/{card_id}/blockers/{blocker_id}")
    if isinstance(data, dict):
        return data
    return {"id": blocker_id}
