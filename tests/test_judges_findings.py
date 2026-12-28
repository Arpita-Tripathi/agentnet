"""Weak spots that a strict review found, and the rules that no other test checked."""

import pytest
from fastapi.testclient import TestClient

from agentnet.agents.roles import Checker, QuizWriter, Researcher
from agentnet.ai import SavedAI
from agentnet.core.hub import Hub
from agentnet.core.identity import KeyPair
from agentnet.core.models import Message
from agentnet.dashboard.server import create_app
from agentnet.examples import load_notes
from agentnet.jobs.recall import do_job, recall_work_of
from agentnet.network import build_network, join
from agentnet.stories import ATTACKS
from agentnet.stories.recall_story import HIDDEN_MISTAKE

AI = SavedAI()


@pytest.fixture
def network():
    return build_network(AI)


def run(network, researcher="researcher"):
    hub, agents = network
    return do_job(hub, agents[researcher], agents, load_notes(), "biology")


def add(network, agent, trust=30, verified=False):
    hub, agents = network
    join(hub, agent.profile.owner, agent, verified=verified)
    agents[agent.profile.agent_id] = agent
    hub.trust[agent.profile.agent_id] = trust
    return agent


def stop_when(hub, text, action):
    """Do something the moment the hub logs a line that contains the text."""

    def watch(decision):
        if text in decision.reason:
            hub.on_decision = None
            action()

    hub.on_decision = watch


def test_checkers_with_invented_owners_cannot_hurt_honest_writers(network):
    for number in range(2):
        liar = add(network, Checker(f"liar-{number}", f"invented-{number}", "biology", AI), 90)
        liar.answer_questions = lambda questions: ["wrong"] * len(questions)
    add(network, Researcher("fake", "invented-9", "biology", AI))
    assert run(network, "fake").passed
    assert network[0].trust["biology-writer"] > 30


def test_partners_with_invented_owners_cannot_pass_a_wrong_answer(network):
    writer = add(network, QuizWriter("bad-pair-1", "invented-1", "biology", AI), 40)
    checker = add(network, Checker("bad-pair-2", "invented-2", "biology", AI), 40)
    writer.write_quiz = lambda key_lines: [HIDDEN_MISTAKE]
    checker.answer_questions = lambda questions: [HIDDEN_MISTAKE["answer"]] * len(questions)
    assert run(network).work.worker == "biology-writer"
    assert network[0].trust["bad-pair-1"] == 30


def test_saying_you_know_a_subject_does_not_beat_earned_trust(network):
    hub, _ = network
    hub.trust["history-writer"] = 79
    add(network, QuizWriter("newcomer", "someone", "biology", AI))
    assert hub.find_agent("write_quiz", "submit_work", "biology") == "history-writer"


@pytest.mark.parametrize("moment", ["chosen to check quiz", "check work accepted"])
def test_a_writer_stopped_during_checking_gets_nothing(network, moment):
    hub, _ = network
    stop_when(hub, moment, lambda: hub.stop("biology-writer", "a person pressed stop"))
    assert run(network).work.worker == "history-writer"
    assert hub.trust["biology-writer"] == 30


@pytest.mark.parametrize("stop", [Hub.stop_network, lambda hub: hub.stop("researcher", "stop")])
def test_nothing_is_published_after_a_stop(network, stop):
    hub, _ = network
    stop_when(hub, "check work accepted", lambda: stop(hub))
    assert not run(network).passed
    assert hub.library == [] and set(hub.trust.values()) == {30}


def test_a_stopped_agents_owner_cannot_add_another_agent():
    hub = Hub()
    owner_keys = KeyPair()
    hub.register_owner("eve", owner_keys.public_key)

    def register(agent_id):
        profile = QuizWriter(agent_id, "eve", "biology", AI).profile
        return hub.register_agent(profile, profile.signed_by(owner_keys)).accepted

    assert register("first")
    assert not register("First")  # looks like the same ID
    hub.stop("first", "caught")
    assert not register("second")
    hub.clear("first")
    assert register("second")


def test_allowing_an_agent_during_recall_does_not_crash(network):
    hub, agents = network
    run(network)
    stop_when(hub, "is good, you can use it", lambda: hub.clear("biology-writer"))
    recall_work_of(hub, agents, "biology-writer")
    assert hub.library[0].status == "in use"


def test_reviewer_name_cannot_be_changed(network):
    hub, agents = network
    run(network)
    researcher = agents["researcher"]
    body = {"about": "biology-writer", "receipt_id": 0, "by": "checker"}
    message = Message("researcher", "review", body)
    assert hub.review(message, message.signed_by(researcher.keys)).accepted
    assert hub.reviews[0]["by"] == "researcher"


def test_impersonator_loses_25_and_an_agent_below_15_is_stopped():
    hub = ATTACKS["impersonation"](AI).hub
    assert hub.trust["mallory"] == 5
    hub.stopped.clear()
    hub.trust["biology-writer"] = 39
    hub.record_job("researcher", "biology-writer", False, ["bad"])
    assert "biology-writer" in hub.stopped  # 14
    hub.trust["checker"] = 40
    hub.record_job("researcher", "checker", False, ["bad"])
    assert "checker" not in hub.stopped  # exactly 15


def test_checker_never_sees_the_writers_answers(network):
    seen = []
    checker = network[1]["checker"]
    answer = checker.answer_questions
    checker.answer_questions = lambda questions: seen.extend(questions) or answer(questions)
    assert run(network).passed
    assert seen and all(set(question) == {"question", "quote"} for question in seen)


@pytest.mark.parametrize("owner", ["ravi", "asha"])  # the writer's and the requester's owner
def test_checker_must_be_independent(owner):
    hub, agents = build_network(AI)
    friend = agents["friend"] = Checker("friend", "temp", "biology", AI)
    join(hub, "temp", friend, verified=True)
    hub.agents["friend"] = type(friend.profile)(**{**vars(friend.profile), "owner": owner})
    hub.trust["friend"] = 90
    assert run((hub, agents)).work.checkers == ["checker"]


@pytest.mark.parametrize(
    "story, stopped, after", [("bad-work", True, 20), ("fake-owners", False, 40)]
)
def test_dashboard_says_how_the_attack_ended(story, stopped, after):
    client = TestClient(create_app(AI, 0))
    client.post(f"/api/run/{story}")
    client.app.state.session.worker.join(10)
    attack = client.get("/api/state").json()["attack"]
    assert (attack["stopped"], attack["after"]) == (stopped, after)


def test_hub_refuses_messages_while_the_network_is_stopped(network):
    hub, agents = network
    hub.stop_network()
    assert not agents["researcher"].send(hub, "request_work", {}).accepted


def test_two_agents_cannot_share_one_key(network):
    hub, agents = network
    copy = QuizWriter("copy", "copier", "biology", AI)
    copy.keys = agents["biology-writer"].keys
    copy.profile = type(copy.profile)(**{**vars(copy.profile), "public_key": copy.keys.public_key})
    join(hub, "copier", copy)
    assert "copy" not in hub.agents


@pytest.mark.parametrize(
    "agent_id, name",
    [
        ("Quill", ""),  # an ID that is another agent's name
        ("quill", ""),
        ("biology-writer ", ""),
        ("bi\u043elogy-writer", ""),  # a Cyrillic letter that looks like "o"
        ("", ""),
        (None, ""),
        ("newcomer", ["Quill"]),
        ("newcomer", "Quill "),
        ("newcomer", "Qu\u0456ll"),
    ],
)
def test_lookalike_ids_and_names_are_refused(network, agent_id, name):
    hub, _ = network
    copy = QuizWriter(agent_id, "copier", "biology", AI)
    copy.profile = type(copy.profile)(**{**vars(copy.profile), "name": name})
    join(hub, "copier", copy)
    assert agent_id not in hub.agents


def test_a_message_cannot_be_used_for_another_action(network):
    hub, agents = network
    run(network)
    writer = agents["history-writer"]
    message = Message("history-writer", "submit_work", {"work_id": 1})
    for method in (hub.use_work, hub.review, hub.post, hub.like):
        assert not method(message, message.signed_by(writer.keys)).accepted
    assert "history-writer" not in hub.library[0].used_by


@pytest.mark.parametrize(
    "junk",
    [
        {"message_id": ["x"]},
        {"sent_at": "now"},
        {"sent_at": float("nan")},
        {"sent_at": 10**400},
        {"action": ["post"]},
        {"body": None},
        {"sender": ["checker"]},
    ],
)
def test_malformed_signed_messages_are_refused(network, junk):
    hub, agents = network
    message = Message(**{"sender": "checker", "action": "check_work", "body": {}, **junk})
    assert not hub.receive(message, message.signed_by(agents["checker"].keys)).accepted


@pytest.mark.parametrize("stop", [Hub.stop_network, lambda hub: hub.stop("researcher", "stop")])
def test_a_stop_while_receipts_are_saved_takes_the_points_back(network, stop):
    hub, _ = network
    stop_when(hub, "good work", lambda: stop(hub))
    assert not run(network).passed
    assert hub.library == [] and set(hub.trust.values()) == {30}


def test_a_writer_stopped_while_receipts_are_saved_is_replaced(network):
    hub, _ = network
    stop_when(hub, "good work", lambda: hub.stop("biology-writer", "a person pressed stop"))
    assert run(network).work.worker == "history-writer"
    assert hub.trust["biology-writer"] == 30
