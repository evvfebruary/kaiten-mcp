"""Checklist and checklist-item endpoint adapters."""

from __future__ import annotations

from typing import Any

from kaiten_mcp.api.client import KaitenClient
from kaiten_mcp.api.models import Checklist, ChecklistItem


async def get_checklist(client: KaitenClient, card_id: int, checklist_id: int) -> Checklist:
    data = await client.get(f"/cards/{card_id}/checklists/{checklist_id}")
    if not isinstance(data, dict):
        raise TypeError("Expected checklist object from Kaiten.")
    return Checklist.model_validate(data)


async def create_checklist(
    client: KaitenClient,
    card_id: int,
    name: str,
    *,
    sort_order: float | None = None,
) -> Checklist:
    payload: dict[str, Any] = {"name": name}
    if sort_order is not None:
        payload["sort_order"] = sort_order
    data = await client.post(f"/cards/{card_id}/checklists", json=payload)
    if not isinstance(data, dict):
        raise TypeError("Expected checklist object from Kaiten.")
    return Checklist.model_validate(data)


async def remove_checklist(client: KaitenClient, card_id: int, checklist_id: int) -> dict[str, Any]:
    data = await client.delete(f"/cards/{card_id}/checklists/{checklist_id}")
    if isinstance(data, dict):
        return data
    return {"id": checklist_id}


async def add_checklist_item(
    client: KaitenClient,
    card_id: int,
    checklist_id: int,
    text: str,
    *,
    checked: bool | None = None,
    due_date: str | None = None,
    responsible_id: int | None = None,
    sort_order: float | None = None,
) -> ChecklistItem:
    payload: dict[str, Any] = {"text": text}
    if checked is not None:
        payload["checked"] = checked
    if due_date is not None:
        payload["due_date"] = due_date
    if responsible_id is not None:
        payload["responsible_id"] = responsible_id
    if sort_order is not None:
        payload["sort_order"] = sort_order
    data = await client.post(f"/cards/{card_id}/checklists/{checklist_id}/items", json=payload)
    if not isinstance(data, dict):
        raise TypeError("Expected checklist item object from Kaiten.")
    return ChecklistItem.model_validate(data)


async def update_checklist_item(
    client: KaitenClient,
    card_id: int,
    checklist_id: int,
    item_id: int,
    payload: dict[str, Any],
) -> ChecklistItem:
    data = await client.patch(
        f"/cards/{card_id}/checklists/{checklist_id}/items/{item_id}",
        json=payload,
    )
    if not isinstance(data, dict):
        raise TypeError("Expected checklist item object from Kaiten.")
    return ChecklistItem.model_validate(data)


async def remove_checklist_item(
    client: KaitenClient,
    card_id: int,
    checklist_id: int,
    item_id: int,
) -> dict[str, Any]:
    data = await client.delete(f"/cards/{card_id}/checklists/{checklist_id}/items/{item_id}")
    if isinstance(data, dict):
        return data
    return {"id": item_id}
