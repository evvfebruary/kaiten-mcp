"""Public compact tool output contracts; optional fields stay absent on the wire."""

from typing import Any, NotRequired, Required

from typing_extensions import TypedDict


class MetricsResult(TypedDict, total=False):
    _metrics: dict[str, Any]


class NamedItem(TypedDict, total=False):
    id: Required[int]
    title: Required[str]
    space_id: int | None
    board_id: int | None
    type: int | None
    sort_order: float | None
    condition: int | None
    parent_column_id: int | None


class TagItem(TypedDict):
    id: int
    name: str
    color: NotRequired[int | None]
    archived: NotRequired[bool | None]


class CardTypeItem(TypedDict):
    id: int
    name: str
    letter: NotRequired[str | None]
    color: NotRequired[int | None]
    archived: NotRequired[bool | None]


class UserItem(TypedDict):
    id: int
    full_name: str | None
    username: NotRequired[str | None]
    email: NotRequired[str | None]


class MemberItem(UserItem):
    type: NotRequired[int | None]


class ChecklistItemResult(TypedDict):
    id: int
    text: str
    checked: bool
    sort_order: NotRequired[float | None]
    due_date: NotRequired[str | None]
    responsible_id: NotRequired[int | None]


class ChecklistSummary(TypedDict):
    id: int
    name: str
    items_total: int
    items_checked: int
    items: list[ChecklistItemResult]


class BlockerItem(TypedDict):
    id: int
    card_id: NotRequired[int | None]
    reason: NotRequired[str | None]
    blocker_id: NotRequired[int | None]
    blocker_card_id: NotRequired[int | None]
    blocker_card_title: NotRequired[str | None]
    released: NotRequired[bool | None]
    created: NotRequired[str | None]


class CommentResult(MetricsResult):
    id: int
    text: str | None
    card_id: int | None
    author_id: int | None
    created: str | None
    truncated: NotRequired[bool]
    text_chars: NotRequired[int]


class TaskResult(MetricsResult, total=False):
    id: Required[int]
    title: Required[str]
    url: Required[str]
    board_id: int
    column_id: int
    lane_id: int
    state: int
    condition: int
    blocked: bool
    due_date: str
    owner_id: int
    board: str
    column: str
    lane: str
    tags: list[TagItem]
    truncated: bool
    type_id: int
    responsible_id: int
    external_id: str
    created: str
    updated: str
    sort_order: float
    properties: dict[str, Any]
    description: str
    description_truncated: bool
    description_chars: int
    description_offset: int
    description_next_offset: int
    checklists: list[ChecklistSummary]


class ItemList[T](MetricsResult):
    items: list[T]
    count: int
    card_id: NotRequired[int]


class Page[T](ItemList[T]):
    offset: int
    limit: int
    has_more: bool
    next_offset: int | None


class Location(TypedDict):
    board_id: int | None
    column_id: int | None
    lane_id: int | None
    sort_order: float | None


class MutationResult(MetricsResult):
    id: int
    title: str
    url: str
    changed: dict[str, Any]
    location: Location


class BoardStructureResult(MetricsResult):
    id: int
    title: str
    space_id: NotRequired[int | None]
    default_card_type_id: NotRequired[int | None]
    columns: list[NamedItem]
    lanes: list[NamedItem]


class UserResult(MetricsResult):
    id: int
    full_name: str | None
    username: NotRequired[str | None]
    email: NotRequired[str | None]


class MemberAdded(MetricsResult):
    card_id: int
    member: MemberItem


class ResponsibleSet(MetricsResult):
    card_id: int
    user_id: int
    type: int


class MemberRemoved(MetricsResult):
    card_id: int
    removed_user_id: int


class ChecklistResult(MetricsResult):
    id: int
    card_id: int
    name: str
    items_total: int
    items_checked: int
    items: list[ChecklistItemResult]


class ChecklistRemoved(MetricsResult):
    card_id: int
    removed_checklist_id: int


class ChecklistItemMutation(MetricsResult):
    card_id: int
    checklist_id: int
    item: ChecklistItemResult


class ChecklistItemRemoved(MetricsResult):
    card_id: int
    checklist_id: int
    removed_item_id: int


class BlockerResult(MetricsResult):
    id: int
    card_id: NotRequired[int | None]
    reason: NotRequired[str | None]
    blocker_id: NotRequired[int | None]
    blocker_card_id: NotRequired[int | None]
    blocker_card_title: NotRequired[str | None]
    released: NotRequired[bool | None]
    created: NotRequired[str | None]


class BlockerRemoved(MetricsResult):
    card_id: int
    removed_blocker_id: int
    released: NotRequired[bool | None]


class TagAdded(MetricsResult):
    card_id: int
    tag: TagItem


class TagRemoved(MetricsResult):
    card_id: int
    removed_tag_id: int


class NamedList(ItemList[NamedItem]):
    space_id: NotRequired[int]
    board_id: NotRequired[int]


class TagList(ItemList[TagItem]):
    pass


class CommentList(ItemList[CommentResult]):
    pass


class MemberList(ItemList[MemberItem]):
    pass


class BlockerList(ItemList[BlockerItem]):
    pass


class TaskPage(Page[TaskResult]):
    pass


class TagPage(Page[TagItem]):
    pass


class CardTypePage(Page[CardTypeItem]):
    pass


class UserPage(Page[UserItem]):
    pass
