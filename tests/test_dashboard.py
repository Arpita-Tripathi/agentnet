import time

import pytest
from fastapi.testclient import TestClient

from agentnet.ai import SavedAI
from agentnet.dashboard.server import create_app
from agentnet.examples import load_notes


def make_client(seconds_per_step=0):
    return TestClient(create_app(SavedAI(), seconds_per_step))


def finish(client):
    for _ in range(500):
        state = client.get("/api/state").json()
        if not state["running"]:
            return state
        time.sleep(0.01)
    raise AssertionError("the run did not finish")


@pytest.mark.parametrize(
    "story", ["quiz", "impersonation", "fake-reviews", "bad-work", "fake-owners", "recall"]
)
def test_every_story_runs(story):
    client = make_client()
    assert client.post(f"/api/run/{story}").status_code == 200
    state = finish(client)
    assert state["error"] == "" and state["log"]


def test_page_and_its_files_load():
    client = make_client()
    for path in ("/", "/web/style.css", "/web/app.js", "/web/fonts/mukta-400-latin.woff2"):
        assert client.get(path).status_code == 200


def test_second_quiz_keeps_the_same_network():
    client = make_client()
    for _ in range(2):
        client.post("/api/run/quiz")
        state = finish(client)
    assert state["jobs"] == 2 and len(state["works"]) == 2


def test_stopping_the_network_during_a_run_ends_it():
    client = make_client(seconds_per_step=0.05)
    client.post("/api/run/quiz")
    assert client.post("/api/run/quiz").status_code == 409  # already running
    client.post("/api/network/stop")
    state = finish(client)
    assert state["works"] == [] and state["network_stopped"]
    assert client.post("/api/run/quiz").status_code == 409
    client.post("/api/network/resume")
    client.post("/api/run/quiz")
    assert len(finish(client)["works"]) == 1


def test_stopped_agent_gets_no_work_until_allowed():
    client = make_client()
    client.post("/api/agents/biology-writer/stop")
    client.post("/api/run/quiz")
    assert finish(client)["works"][0]["by"] == "history-writer"
    client.post("/api/agents/biology-writer/clear")
    client.post("/api/run/quiz")
    assert finish(client)["works"][1]["by"] == "biology-writer"


def test_person_can_settle_held_work():
    client = make_client()
    client.post("/api/run/quiz")
    finish(client)
    assert client.post("/api/works/1/remove").status_code == 409  # it is not on hold
    hub = client.app.state.session.hub
    hub.library[0].status = "on hold"
    assert client.post("/api/works/1/remove").json()["works"][0]["status"] == "removed"
    assert hub.trust["biology-writer"] == 30


def test_unknown_names_are_refused():
    client = make_client()
    for path in ("/api/run/x", "/api/run/quiz?subject=x", "/api/agents/x/stop", "/api/network/x"):
        assert client.post(path).status_code == 404


@pytest.mark.parametrize("story", ["fake-reviews", "bad-work", "recall"])
def test_stopping_any_story_shows_no_error(story):
    client = make_client(seconds_per_step=0.02)
    client.post(f"/api/run/{story}")
    client.post("/api/network/stop")
    assert finish(client)["error"] == ""


def test_own_notes_make_a_quiz():
    client = make_client()
    own = {"subject": " Plants ", "notes": load_notes("biology")}
    assert client.post("/api/quiz", json=own).status_code == 200
    state = finish(client)
    assert state["error"] == "" and len(state["works"]) == 1
    assert client.app.state.session.hub.library[0].subject == "plants"


def test_own_notes_without_live_ai_show_a_clear_error():
    client = make_client()
    client.post("/api/quiz", json={"subject": "chemistry", "notes": "Water boils at 100 degrees."})
    state = finish(client)
    assert "use a live AI" in state["error"] and state["works"] == []


@pytest.mark.parametrize(
    "subject, notes",
    [
        ("", "Some notes."),
        ("chemistry", "  "),
        ("x" * 41, "Some notes."),
        ("chemistry", "x" * 5001),
    ],
)
def test_empty_or_too_long_notes_are_refused(subject, notes):
    client = make_client()
    reply = client.post("/api/quiz", json={"subject": subject, "notes": notes})
    assert reply.status_code == 400 and isinstance(reply.json()["detail"], str)
    assert client.get("/api/state").json()["jobs"] == 0


def test_agents_post_after_a_quiz_and_when_asked():
    client = make_client()
    client.post("/api/run/quiz")
    first = finish(client)
    assert (
        len(first["posts"]) == 3
        and all(p["about_job"] for p in first["posts"])
        and first["receipts"]
        and first["writing"] == ""
    )
    assert client.post("/api/talk").status_code == 200
    second = finish(client)
    assert second["jobs"] == 1 and not second["posts"][-1]["about_job"]


def test_a_hosted_page_works_only_on_its_own_address(monkeypatch):
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "agentnet.example")
    client = make_client()
    host = {"Host": "agentnet.example"}
    assert (
        client.post(
            "/api/network/stop", headers={**host, "Origin": "https://agentnet.example"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/network/stop", headers={**host, "Origin": "https://evil.example"}
        ).status_code
        == 403
    )
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 400
