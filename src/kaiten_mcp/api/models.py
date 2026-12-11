"""Focused Kaiten response models (extra fields ignored)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _coerce_none_list(value: object) -> object:
    return [] if value is None else value


class KaitenModel(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)


class NamedRef(KaitenModel):
    id: int | None = None
    title: str | None = None
    name: str | None = None


class Tag(KaitenModel):
    id: int
    name: str
    color: int | None = None
    archived: bool | None = None


class User(KaitenModel):
    id: int
    full_name: str | None = None
    username: str | None = None
    email: str | None = None
    type: int | None = None
    activated: bool | None = None


class CardType(KaitenModel):
    id: int
    name: str
    letter: str | None = None
    color: int | None = None
    archived: bool | None = None


class ChecklistItem(KaitenModel):
    id: int
    text: str = ""
    checked: bool = False
    checklist_id: int | None = None
    sort_order: float | None = None
    due_date: str | None = None
    responsible_id: int | None = None
    deleted: bool | None = None


class Checklist(KaitenModel):
    id: int
    name: str = ""
    sort_order: float | None = None
    items: list[ChecklistItem] = Field(default_factory=list)

    @field_validator("items", mode="before")
    @classmethod
    def _default_items(cls, value: object) -> object:
        return _coerce_none_list(value)


class Blocker(KaitenModel):
    id: int
    card_id: int | None = None
    reason: str | None = None
    blocker_id: int | None = None
    blocker_card_id: int | None = None
    blocker_card_title: str | None = None
    released: bool | None = None
    created: str | None = None


class Comment(KaitenModel):
    id: int
    text: str = ""
    card_id: int | None = None
    author_id: int | None = None
    created: str | None = None
    updated: str | None = None
    edited: bool | None = None


class Space(KaitenModel):
    id: int
    title: str
    uid: str | None = None


class Column(KaitenModel):
    id: int
    title: str
    board_id: int | None = None
    type: int | None = None
    sort_order: float | None = None
    column_id: int | None = None


class Lane(KaitenModel):
    id: int
    title: str
    board_id: int | None = None
    sort_order: float | None = None
    condition: int | None = None


class Board(KaitenModel):
    id: int
    title: str
    space_id: int | None = None
    uid: str | None = None
    default_card_type_id: int | None = None
    columns: list[Column] = Field(default_factory=list)
    lanes: list[Lane] = Field(default_factory=list)

    @field_validator("columns", "lanes", mode="before")
    @classmethod
    def _default_structure(cls, value: object) -> object:
        return _coerce_none_list(value)


class Card(KaitenModel):
    id: int
    title: str
    description: str | None = None
    board_id: int | None = None
    column_id: int | None = None
    lane_id: int | None = None
    space_id: int | None = None
    owner_id: int | None = None
    responsible_id: int | None = None
    type_id: int | None = None
    state: int | None = None
    condition: int | None = None
    blocked: bool | None = None
    blocking_card: bool | None = None
    comments_total: int | None = None
    sort_order: float | None = None
    due_date: str | None = None
    created: str | None = None
    updated: str | None = None
    external_id: str | None = None
    properties: dict[str, Any] | None = None
    tags: list[Tag] = Field(default_factory=list)
    checklists: list[Checklist] = Field(default_factory=list)
    board: NamedRef | None = None
    column: NamedRef | None = None
    lane: NamedRef | None = None
    owner: NamedRef | None = None

    @field_validator("tags", "checklists", mode="before")
    @classmethod
    def _default_lists(cls, value: object) -> object:
        return _coerce_none_list(value)
