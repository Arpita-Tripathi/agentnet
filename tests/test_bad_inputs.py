"""Agents that misbehave in ways the three attacks don't cover."""

import pytest
from fastapi.testclient import TestClient

from agentnet.ai import AIError, SavedAI
from agentnet.core.models import Message
from agentnet.dashboard.server import create_app
from agentnet.examples import load_notes
from agentnet.jobs.checks import compare_answers
from agentnet.jobs.recall import do_job
from agentnet.network import build_network


@pytest.fixture
def network():
    return build_network(SavedAI())


def run(network, notes=None):
    hub, agents = network
    return do_job(hub, agents["researcher"], agents, notes or load_notes(), "biology")


def crash(*_):
    raise RuntimeError("agent crashed")


@pytest.mark.parametrize("junk", [None, "text", ["text"], [None], {"a": 1}, [{}]])
def test_junk_from_a_writer_is_bad_work(network, junk):
    hub, agents = network
    agents["biology-writer"].write_quiz = lambda key_lines: junk
    assert run(network).work.worker == "history-writer"
    assert hub.trust["biology-writer"] == 5


@pytest.mark.parametrize("junk", [None, 5, "text", [1, 2, 3], [None] * 3, ["one"]])
def test_junk_from_a_checker_does_not_hurt_the_writer(network, junk):
    hub, agents = network
    agents["checker"].answer_questions = lambda questions: junk
    assert run(network).passed
    assert hub.trust["biology-writer"] == 33 and hub.trust["checker"] == 20


def test_crashed_agents_are_replaced_and_not_blamed(network):
    hub, agents = network
    agents["biology-writer"].write_quiz = crash
    agents["checker"].answer_questions = crash
    work = run(network).work
    assert (work.worker, work.checkers) == ("history-writer", ["checker-2"])
    assert hub.trust["biology-writer"] == hub.trust["checker"] == 30


def test_writer_cannot_change_a_quiz_after_it_passed(network):
    _, agents = network
    quiz = [dict(item) for item in SavedAI().replies["biology"]["quiz"]]
    agents["biology-writer"].write_quiz = lambda key_lines: quiz
    work = run(network).work
    quiz[0]["answer"] = "changed later"
    assert work.quiz[0]["answer"] == "Chlorophyll"


@pytest.mark.parametrize("signature", ["", "zz", "00" * 64, None, 5])
def test_junk_signatures_are_refused(network, signature):
    hub, _ = network
    assert not hub.receive(Message("checker", "check_work", {}), signature).accepted


def test_ai_failure_blames_nobody(network):
    hub, _ = network
    with pytest.raises(AIError):
        run(network, notes="Harappa was excavated in the 1920s.")
    assert set(hub.trust.values()) == {30}


def test_special_spaces_and_hyphens_are_the_same_answer():
    assert compare_answers([{"answer": "carbon\u202fdioxide"}], ["carbon dioxide"]) == {}
    assert compare_answers([{"answer": "by\u2011product"}], ["by-product"]) == {}


def test_other_websites_cannot_use_the_dashboard():
    client = TestClient(create_app(SavedAI(), 0))
    other = {"Origin": "https://other.example"}
    assert client.post("/api/run/quiz", headers=other).status_code == 403
    assert client.get("/", headers={"Host": "other.example"}).status_code == 400
    same = {"Origin": "http://testserver"}
    assert client.post("/api/run/quiz", headers=same).status_code == 200


def test_a_list_instead_of_an_agent_id_is_refused(network):
    hub, agents = network
    asker = agents["researcher"]
    assert not asker.post(hub, "question", "Hello?", to=["checker"]).accepted
    assert not asker.review(hub, ["checker"], None, "Great work").accepted
