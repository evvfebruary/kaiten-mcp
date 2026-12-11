"""Explicit inventory connecting public tools to Kaiten API contracts."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Contract:
    method: str
    path: str
    docs: str
    arguments: dict[str, Any]
    response: Any
    query: dict[str, str] | None = None
    body: dict[str, Any] | None = None


CARD = {"id": 11, "title": "Contract", "board_id": 2, "column_id": 3, "lane_id": 4}
TAG = {"id": 8, "name": "mcp-test"}
COMMENT = {"id": 9, "card_id": 11, "text": "contract"}
USER = {"id": 7, "full_name": "Test User", "username": "test", "email": "test@example.org"}
MEMBER = {**USER, "type": 1}
CHECKLIST = {"id": 12, "card_id": 11, "name": "Review"}
ITEM = {"id": 13, "checklist_id": 12, "text": "Test", "checked": False}
BLOCKER = {"id": 14, "card_id": 11, "blocker_id": 7, "reason": "Waiting", "released": False}
CONTRACTS = {
    "get_board_structure": Contract(
        "GET",
        "/boards/2",
        "/boards/get-board",
        {"board_id": 2},
        {
            "id": 2,
            "title": "Test",
            "default_card_type_id": 5,
            "columns": [{"id": 3, "title": "Todo"}],
            "lanes": [{"id": 4, "title": "Team"}],
        },
    ),
    "list_card_types": Contract(
        "GET",
        "/card-types",
        "/card-types/get-list-of-card-types",
        {"offset": 1, "limit": 2},
        [{"id": 5, "name": "Task", "letter": "T", "color": 4}],
        query={"offset": "1", "limit": "2"},
    ),
    "get_current_user": Contract("GET", "/users/current", "/users/retrieve-current-user", {}, USER),
    "list_users": Contract(
        "GET",
        "/users",
        "/users/retrieve-list-of-users",
        {"ids": "7,8", "query": "Test", "include_inactive": False},
        [USER],
        query={
            "offset": "0",
            "limit": "20",
            "ids": "7,8",
            "query": "Test",
            "include_inactive": "false",
        },
    ),
    "list_task_members": Contract(
        "GET",
        "/cards/11/members",
        "/card-members/retrieve-list-of-card-members",
        {"card_id": 11},
        [MEMBER, {"id": 8, "type": 2}],
    ),
    "add_task_member": Contract(
        "POST",
        "/cards/11/members",
        "/card-members/add-member-to-card",
        {"card_id": 11, "user_id": 7},
        MEMBER,
        body={"user_id": 7},
    ),
    "set_task_responsible": Contract(
        "PATCH",
        "/cards/11/members/7",
        "/card-members/update-member-role",
        {"card_id": 11, "user_id": 7},
        {"card_id": 11, "user_id": 7, "type": 2},
        body={"type": 2},
    ),
    "remove_task_member": Contract(
        "DELETE",
        "/cards/11/members/7",
        "/card-members/remove-member-from-card",
        {"card_id": 11, "user_id": 7},
        {"id": 7},
    ),
    "get_checklist": Contract(
        "GET",
        "/cards/11/checklists/12",
        "/card-checklists/retrieve-card-checklist",
        {"card_id": 11, "checklist_id": 12},
        {**CHECKLIST, "items": [ITEM]},
    ),
    "create_checklist": Contract(
        "POST",
        "/cards/11/checklists",
        "/card-checklists/add-checklist-to-card",
        {"card_id": 11, "name": "Review"},
        CHECKLIST,
        body={"name": "Review"},
    ),
    "remove_checklist": Contract(
        "DELETE",
        "/cards/11/checklists/12",
        "/card-checklists/remove-checklist-from-card",
        {"card_id": 11, "checklist_id": 12},
        {"id": 12},
    ),
    "add_checklist_item": Contract(
        "POST",
        "/cards/11/checklists/12/items",
        "/card-checklist-items/add-item-to-checklist",
        {"card_id": 11, "checklist_id": 12, "text": "Test", "checked": False},
        ITEM,
        body={"text": "Test", "checked": False},
    ),
    "update_checklist_item": Contract(
        "PATCH",
        "/cards/11/checklists/12/items/13",
        "/card-checklist-items/update-checklist-item",
        {"card_id": 11, "checklist_id": 12, "item_id": 13, "checked": True},
        {**ITEM, "checked": True},
        body={"checked": True},
    ),
    "remove_checklist_item": Contract(
        "DELETE",
        "/cards/11/checklists/12/items/13",
        "/card-checklist-items/remove-checklist-item",
        {"card_id": 11, "checklist_id": 12, "item_id": 13},
        {"id": 13},
    ),
    "list_task_blockers": Contract(
        "GET",
        "/cards/11/blockers",
        "/card-blockers/retrieve-card-blockers-list",
        {"card_id": 11},
        [BLOCKER],
        query={"limit": "100", "offset": "0"},
    ),
    "add_task_blocker": Contract(
        "POST",
        "/cards/11/blockers",
        "/card-blockers/block-card",
        {"card_id": 11, "reason": "Waiting"},
        BLOCKER,
        body={"reason": "Waiting"},
    ),
    "remove_task_blocker": Contract(
        "DELETE",
        "/cards/11/blockers/14",
        "/card-blockers/delete-card-blockers",
        {"card_id": 11, "blocker_id": 14},
        {**BLOCKER, "released": True},
    ),
    "list_spaces": Contract(
        "GET", "/spaces", "/spaces/retrieve-list-of-spaces", {}, [{"id": 1, "title": "Test"}]
    ),
    "list_boards": Contract(
        "GET",
        "/spaces/1/boards",
        "/space-boards/get-list-of-boards",
        {"space_id": 1},
        [{"id": 2, "title": "Test", "space_id": 1}],
    ),
    "list_columns": Contract(
        "GET",
        "/boards/2/columns",
        "/columns/get-list-of-columns",
        {"board_id": 2},
        [{"id": 3, "title": "Todo"}],
    ),
    "list_lanes": Contract(
        "GET",
        "/boards/2/lanes",
        "/lanes/get-list-of-lanes",
        {"board_id": 2},
        [{"id": 4, "title": "Test"}],
    ),
    "create_task": Contract(
        "POST",
        "/cards",
        "/cards/create-new-card",
        {"title": "Contract", "board_id": 2},
        CARD,
        body={"title": "Contract", "board_id": 2},
    ),
    "get_task": Contract("GET", "/cards/11", "/cards/retrieve-card", {"card_id": 11}, CARD),
    "list_tasks": Contract(
        "GET",
        "/cards",
        "/cards/retrieve-card-list",
        {"board_id": 2},
        [CARD],
        query={"board_id": "2", "offset": "0", "limit": "20"},
    ),
    "update_task": Contract(
        "PATCH",
        "/cards/11",
        "/cards/update-card",
        {"card_id": 11, "title": "Contract"},
        CARD,
        body={"title": "Contract"},
    ),
    "move_task": Contract(
        "PATCH",
        "/cards/11",
        "/cards/update-card",
        {"card_id": 11, "column_id": 3},
        CARD,
        body={"column_id": 3},
    ),
    "add_comment": Contract(
        "POST",
        "/cards/11/comments",
        "/card-comments/add-comment",
        {"card_id": 11, "text": "contract"},
        COMMENT,
        body={"text": "contract"},
    ),
    "list_comments": Contract(
        "GET",
        "/cards/11/comments",
        "/card-comments/retrieve-card-comments",
        {"card_id": 11},
        [COMMENT],
    ),
    "list_tags": Contract(
        "GET",
        "/tags",
        "/tags/retrieve-list-of-tags",
        {},
        [TAG],
        query={"offset": "0", "limit": "20"},
    ),
    "get_task_tags": Contract(
        "GET", "/cards/11/tags", "/card-tags/rertrieve-list-of-tags", {"card_id": 11}, [TAG]
    ),
    "add_tag_to_task": Contract(
        "POST",
        "/cards/11/tags",
        "/card-tags/add-tag",
        {"card_id": 11, "name": "mcp-test"},
        TAG,
        body={"name": "mcp-test"},
    ),
    "remove_tag_from_task": Contract(
        "DELETE",
        "/cards/11/tags/8",
        "/card-tags/remove-tag-from-card",
        {"card_id": 11, "tag_id": 8},
        {"id": 8},
    ),
}
READ_TOOLS = frozenset(name for name, contract in CONTRACTS.items() if contract.method == "GET")
