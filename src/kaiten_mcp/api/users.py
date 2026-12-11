"""User and card-member endpoint adapters."""

from __future__ import annotations

from typing import Any

from kaiten_mcp.api.client import KaitenClient
from kaiten_mcp.api.errors import KaitenError
from kaiten_mcp.api.models import User


async def get_current_user(client: KaitenClient) -> User:
    data = await client.get("/users/current")
    if not isinstance(data, dict):
        raise TypeError("Expected user object from Kaiten.")
    return User.model_validate(data)


async def list_users(
    client: KaitenClient,
    *,
    query: str | None = None,
    ids: str | None = None,
    include_inactive: bool | None = None,
    offset: int = 0,
    limit: int = 20,
) -> list[User]:
    params: dict[str, Any] = {}
    if query:
        params["query"] = query
    if ids:
        params["ids"] = ids
    if include_inactive is not None:
        params["include_inactive"] = str(include_inactive).lower()
    raw = await client.get_paginated("/users", params=params, offset=offset, limit=limit)
    return [User.model_validate(item) for item in raw]


async def list_card_members(client: KaitenClient, card_id: int) -> list[User]:
    data = await client.get(f"/cards/{card_id}/members")
    if data is None:
        return []
    if not isinstance(data, list):
        raise TypeError("Expected member list from Kaiten.")
    return [User.model_validate(item) for item in data]


async def add_card_member(client: KaitenClient, card_id: int, user_id: int) -> User:
    data = await client.post(f"/cards/{card_id}/members", json={"user_id": user_id})
    if not isinstance(data, dict):
        raise TypeError("Expected member object from Kaiten.")
    return User.model_validate(data)


async def set_card_responsible(client: KaitenClient, card_id: int, user_id: int) -> dict[str, Any]:
    data = await client.patch(f"/cards/{card_id}/members/{user_id}", json={"type": 2})
    expected = {"card_id": card_id, "user_id": user_id, "type": 2}
    if not isinstance(data, dict) or any(data.get(k) != v for k, v in expected.items()):
        raise KaitenError("Kaiten did not confirm the requested assignment. Check task members.")
    return expected


async def remove_card_member(client: KaitenClient, card_id: int, user_id: int) -> dict[str, Any]:
    data = await client.delete(f"/cards/{card_id}/members/{user_id}")
    if isinstance(data, dict):
        return data
    return {"id": user_id}
