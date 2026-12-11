"""Exercise the complete live lifecycle against a stateful fake, including cleanup failures."""

import json

import httpx
import pytest
import respx

from kaiten_mcp.checks.live import LiveConfig, board_lock, run_live
from kaiten_mcp.checks.registry import CONTRACTS
from kaiten_mcp.config import get_settings

CONFIG = LiveConfig(1, 2, 3, 5, 4, 8, "mcp-test")


@pytest.mark.parametrize(
    "failure", [None, "move", "cleanup", "preflight", "item", "blocker", "wrong_card"]
)
@respx.mock
async def test_lifecycle_and_cleanup(failure, monkeypatch):
    monkeypatch.setenv("KAITEN_API_TOKEN", "live-test-token")
    get_settings().max_retries = 0
    card = {}
    comments = []
    tags = []
    deleted = []
    checklists = []
    blockers = []
    member_calls = []

    def handle(request):
        path = request.url.path.removeprefix("/api/v1")
        method = request.method
        payload = json.loads(request.content) if request.content else {}
        if "/members" in path:
            member_calls.append((method, path))
        if path == "/spaces":
            result = [{"id": 1, "title": "Test"}]
        elif path == "/spaces/1/boards":
            result = [{"id": 2, "title": "Test"}]
        elif path == "/boards/2":
            result = {
                "id": 2,
                "title": "Test",
                "columns": [{"id": 3, "title": "Todo"}],
                "lanes": [{"id": 4, "title": "Test"}],
            }
        elif path == "/card-types":
            result = [{"id": 1, "name": "Task"}]
        elif path == "/users/current":
            result = {"id": 7, "full_name": "Test"}
        elif path == "/users":
            assert request.url.params["ids"] == "7"
            result = [{"id": 7}]
        elif path == "/boards/2/columns":
            result = [{"id": 3, "title": "Todo"}, {"id": 5, "title": "Done"}]
        elif path == "/boards/2/lanes":
            result = [{"id": 4, "title": "Test"}]
        elif path == "/tags":
            result = [] if failure == "preflight" else [{"id": 8, "name": "mcp-test"}]
        elif path == "/cards" and method == "POST":
            assert "responsible_id" not in payload and "owner_id" not in payload
            card.update(id=11, checklists=checklists, **payload)
            if failure == "wrong_card":
                card["title"] = "Unrelated"
            result = card
        elif path == "/cards":
            result = [card]
        elif path == "/cards/11" and method == "DELETE":
            deleted.append(11)
            return httpx.Response(503 if failure == "cleanup" else 204)
        elif path == "/cards/11":
            if failure == "move" and "column_id" in payload:
                return httpx.Response(403, json={"message": "no"})
            card.update(payload)
            result = card
        elif path == "/cards/11/members" and method == "GET":
            result = []
        elif path == "/cards/11/checklists" and method == "POST":
            checklists.append({"id": 12, "items": [], **payload})
            result = checklists[0]
        elif path == "/cards/11/checklists/12" and method == "GET":
            result = checklists[0]
        elif path == "/cards/11/checklists/12" and method == "DELETE":
            assert not checklists[0]["items"]
            checklists.clear()
            result = {"id": 12}
        elif path == "/cards/11/checklists/12/items" and method == "POST":
            result = {"id": 13, "checked": False, **payload}
            checklists[0]["items"].append(result)
        elif path == "/cards/11/checklists/12/items/13" and method == "PATCH":
            if failure == "item":
                return httpx.Response(403)
            result = checklists[0]["items"][0]
            result.update(payload)
        elif path == "/cards/11/checklists/12/items/13" and method == "DELETE":
            checklists[0]["items"].clear()
            result = {"id": 13}
        elif path == "/cards/11/blockers" and method == "POST":
            assert set(payload) == {"reason"}
            result = {"id": 14, "released": False, **payload}
            blockers.append(result)
        elif path == "/cards/11/blockers" and method == "GET":
            result = blockers
        elif path == "/cards/11/blockers/14" and method == "DELETE":
            if failure == "blocker":
                return httpx.Response(403)
            result = blockers[0]
            result["released"] = True
        elif path == "/cards/11/comments":
            if method == "POST":
                comments.append({"id": 9, "card_id": 11, **payload})
                result = comments[-1]
            else:
                result = comments
        elif path == "/cards/11/tags/8":
            tags.clear()
            result = {"id": 8}
        elif path == "/cards/11/tags":
            if method == "POST":
                tags.append({"id": 8, "name": payload["name"]})
                result = tags[-1]
            else:
                result = tags
        else:
            raise AssertionError(f"Unexpected request: {method} {path}")
        return httpx.Response(200, json=result)

    respx.route().mock(side_effect=handle)
    result = await run_live(CONFIG)
    assert result["status"] == ("passed" if failure is None else "failed")
    assert deleted == ([] if failure in {"preflight", "wrong_card"} else [11])
    assert "live-test-token" not in json.dumps(result)
    offline = {"add_task_member", "set_task_responsible", "remove_task_member"}
    assert {row["name"] for row in result["tools"] if row["status"] == "offline_only"} == offline
    assert all(method == "GET" for method, _ in member_calls)
    if failure is None:
        assert member_calls == [("GET", "/cards/11/members")]
        assert not checklists and blockers[0]["released"]
        assert {row["name"] for row in result["tools"] if row["status"] == "passed"} == set(
            CONTRACTS
        ) - offline
    elif failure == "cleanup":
        assert result["cleanup"] == {"status": "failed", "card_id": 11, "error_type": "KaitenError"}
    elif failure == "move":
        assert result["cleanup"]["status"] == "passed"
        assert (
            next(row for row in result["tools"] if row["name"] == "add_comment")["status"]
            == "skipped"
        )


def test_live_requires_explicit_configuration():
    with pytest.raises(ValueError, match="KAITEN_API_TOKEN"):
        LiveConfig.from_env()


def test_board_lock_blocks_overlapping_run():
    with (
        board_lock(CONFIG),
        pytest.raises(ValueError, match="Another local live run"),
        board_lock(CONFIG),
    ):
        pass
