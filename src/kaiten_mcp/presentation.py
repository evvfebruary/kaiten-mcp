"""Compact, token-efficient presentation of Kaiten data for MCP tools."""

from __future__ import annotations

from typing import Any

from kaiten_mcp.api.models import (
    Blocker,
    Board,
    Card,
    CardType,
    Checklist,
    ChecklistItem,
    Column,
    Comment,
    Lane,
    Tag,
    User,
)
from kaiten_mcp.config import Settings, get_settings


def truncate_text(value: str | None, limit: int) -> tuple[str | None, bool]:
    if value is None:
        return None, False
    if len(value) <= limit:
        return value, False
    return value[: max(limit - 1, 0)] + "…", True


def task_url(card_id: int, *, settings: Settings | None = None) -> str:
    cfg = settings or get_settings()
    return f"{cfg.company_origin}/{card_id}"


def _named(value: Any) -> str | None:
    if value is None:
        return None
    title = getattr(value, "title", None) or getattr(value, "name", None)
    if isinstance(title, str) and title.strip():
        return title
    return None


def _omit_none(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value is not None}


def summarize_column(column: Column, *, board_id: int | None = None) -> dict[str, Any]:
    return {
        "id": column.id,
        "title": column.title,
        "board_id": column.board_id if column.board_id is not None else board_id,
        "type": column.type,
        "sort_order": column.sort_order,
        "parent_column_id": column.column_id,
    }


def summarize_lane(lane: Lane, *, board_id: int | None = None) -> dict[str, Any]:
    return {
        "id": lane.id,
        "title": lane.title,
        "board_id": lane.board_id if lane.board_id is not None else board_id,
        "sort_order": lane.sort_order,
        "condition": lane.condition,
    }


def summarize_board_structure(board: Board) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": board.id,
        "title": board.title,
        "space_id": board.space_id,
        "default_card_type_id": board.default_card_type_id,
        "columns": [summarize_column(col, board_id=board.id) for col in board.columns],
        "lanes": [summarize_lane(lane, board_id=board.id) for lane in board.lanes],
    }
    return _omit_none(payload)


def summarize_card_type(card_type: CardType) -> dict[str, Any]:
    return _omit_none(
        {
            "id": card_type.id,
            "name": card_type.name,
            "letter": card_type.letter,
            "color": card_type.color,
            "archived": card_type.archived,
        }
    )


def summarize_user(user: User) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": user.id,
        "full_name": user.full_name,
    }
    if user.username is not None:
        payload["username"] = user.username
    if user.email is not None:
        payload["email"] = user.email
    return payload


def summarize_member(user: User) -> dict[str, Any]:
    payload = summarize_user(user)
    if user.type is not None:
        payload["type"] = user.type
    return payload


def summarize_checklist_item(item: ChecklistItem) -> dict[str, Any]:
    return _omit_none(
        {
            "id": item.id,
            "text": item.text,
            "checked": item.checked,
            "sort_order": item.sort_order,
            "due_date": item.due_date,
            "responsible_id": item.responsible_id,
        }
    )


def summarize_checklist_summary(checklist: Checklist) -> dict[str, Any]:
    active_items = [item for item in checklist.items if not item.deleted]
    return {
        "id": checklist.id,
        "name": checklist.name,
        "items_total": len(active_items),
        "items_checked": sum(1 for item in active_items if item.checked),
        "items": [summarize_checklist_item(item) for item in active_items],
    }


def summarize_checklist(checklist: Checklist, *, card_id: int) -> dict[str, Any]:
    summary = summarize_checklist_summary(checklist)
    summary["card_id"] = card_id
    return summary


def summarize_blocker(blocker: Blocker) -> dict[str, Any]:
    return _omit_none(
        {
            "id": blocker.id,
            "card_id": blocker.card_id,
            "reason": blocker.reason,
            "blocker_id": blocker.blocker_id,
            "blocker_card_id": blocker.blocker_card_id,
            "blocker_card_title": blocker.blocker_card_title,
            "released": blocker.released,
            "created": blocker.created,
        }
    )


def summarize_card(card: Card, *, settings: Settings | None = None) -> dict[str, Any]:
    cfg = settings or get_settings()
    title, title_truncated = truncate_text(card.title, cfg.max_list_item_title_chars)
    tags = [{"id": tag.id, "name": tag.name} for tag in card.tags[:5]]
    payload: dict[str, Any] = {
        "id": card.id,
        "title": title,
        "board_id": card.board_id,
        "column_id": card.column_id,
        "lane_id": card.lane_id,
        "state": card.state,
        "condition": card.condition,
        "due_date": card.due_date,
        "owner_id": card.owner_id,
        "url": task_url(card.id, settings=cfg),
    }
    if card.blocked:
        payload["blocked"] = True
    board_name = _named(card.board)
    column_name = _named(card.column)
    lane_name = _named(card.lane)
    if board_name:
        payload["board"] = board_name
    if column_name:
        payload["column"] = column_name
    if lane_name:
        payload["lane"] = lane_name
    if tags:
        payload["tags"] = tags
    if title_truncated:
        payload["truncated"] = True
    return _omit_none(payload)


def detail_card(
    card: Card,
    *,
    include_description: bool = False,
    description_offset: int = 0,
    description_max_chars: int | None = None,
    include_checklists: bool = False,
    settings: Settings | None = None,
) -> dict[str, Any]:
    cfg = settings or get_settings()
    summary = summarize_card(card, settings=cfg)
    summary.update(
        {
            "type_id": card.type_id,
            "responsible_id": card.responsible_id,
            "external_id": card.external_id,
            "created": card.created,
            "updated": card.updated,
            "sort_order": card.sort_order,
            "properties": card.properties or {},
        }
    )
    if include_description and card.description is not None:
        offset = max(description_offset, 0)
        limit = min(description_max_chars or cfg.max_description_chars, cfg.max_description_chars)
        total = len(card.description)
        chunk = card.description[offset : offset + limit]
        summary["description"] = chunk
        if offset:
            summary["description_offset"] = offset
        if offset or len(chunk) < total:
            summary["description_chars"] = total
        if offset + len(chunk) < total:
            summary["description_truncated"] = True
            summary["description_next_offset"] = offset + len(chunk)
    if include_checklists:
        summary["checklists"] = [summarize_checklist_summary(cl) for cl in card.checklists]
    return _omit_none(summary)


def mutation_result(
    card: Card,
    *,
    changed: dict[str, Any],
    settings: Settings | None = None,
) -> dict[str, Any]:
    cfg = settings or get_settings()
    return {
        "id": card.id,
        "title": card.title,
        "url": task_url(card.id, settings=cfg),
        "changed": changed,
        "location": {
            "board_id": card.board_id,
            "column_id": card.column_id,
            "lane_id": card.lane_id,
            "sort_order": card.sort_order,
        },
    }


def paginated(
    items: list[Any],
    *,
    offset: int,
    limit: int,
    requested_limit: int,
) -> dict[str, Any]:
    has_more = len(items) >= requested_limit
    next_offset = offset + len(items) if has_more else None
    return {
        "items": items,
        "count": len(items),
        "offset": offset,
        "limit": limit,
        "has_more": has_more,
        "next_offset": next_offset,
    }


def summarize_tag(tag: Tag) -> dict[str, Any]:
    return {"id": tag.id, "name": tag.name, "color": tag.color, "archived": tag.archived}


def summarize_comment(
    comment: Comment,
    *,
    settings: Settings | None = None,
) -> dict[str, Any]:
    cfg = settings or get_settings()
    text, truncated = truncate_text(comment.text, cfg.max_comment_chars)
    payload: dict[str, Any] = {
        "id": comment.id,
        "card_id": comment.card_id,
        "author_id": comment.author_id,
        "created": comment.created,
        "text": text,
    }
    if truncated:
        payload["truncated"] = True
        payload["text_chars"] = len(comment.text)
    return payload


def clamp_limit(limit: int | None, settings: Settings | None = None) -> int:
    cfg = settings or get_settings()
    if limit is None:
        return cfg.default_page_size
    return min(max(limit, 1), cfg.max_page_size)
