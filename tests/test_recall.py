import pytest

from agentnet.ai import SavedAI
from agentnet.examples import load_notes
from agentnet.jobs.recall import do_job, recall_work_of
from agentnet.network import build_network
from agentnet.stories.recall_story import run_recall_story


@pytest.fixture
def network():
    return build_network(SavedAI())


def run(network):
    hub, agents = network
    return do_job(hub, agents["researcher"], agents, load_notes(), "biology")


def lie(questions):
    return ["wrong"] * len(questions)


def test_one_lying_checker_cannot_hurt_a_good_writer(network):
    hub, agents = network
    agents["checker"].answer_questions = lie
    assert run(network).work.worker == "biology-writer"
    assert hub.trust["biology-writer"] == 33
    assert hub.trust["checker"] == 20 and hub.trust["checker-2"] == 33


def test_nobody_is_blamed_without_a_second_checker(network):
    hub, agents = network
    agents["checker"].answer_questions = lie
    hub.stop("checker-2", "human pressed stop")
    assert not run(network).passed
    assert hub.trust["biology-writer"] == hub.trust["checker"] == 30


def test_recall_keeps_good_work_and_replaces_bad_work():
    hub, _, before = run_recall_story(SavedAI())
    good, bad, *new = hub.library
    assert (good.status, bad.status) == ("in use", "removed")
    assert all(w.worker != "sneaky-writer" and w.status == "in use" for w in new)
    assert any("test-maker" in w.used_by for w in new)
    assert "partner-checker" not in new[-1].checkers and "partner-checker" in hub.flagged
    assert "sneaky-writer" in hub.stopped
    assert hub.trust["partner-checker"] < before["partner-checker"]
    assert hub.receipt_book.is_unchanged()


def test_points_from_bad_work_are_taken_back_exactly():
    hub, _, before = run_recall_story(SavedAI())
    earned = hub.library[1].receipts[0].trust_change
    assert earned > 0
    assert hub.trust["sneaky-writer"] == round(before["sneaky-writer"] - 25 - earned, 1)


def test_users_are_told_what_to_use_instead():
    hub, _, _ = run_recall_story(SavedAI())
    assert any("use quiz" in notice and "instead" in notice for notice in hub.notices["test-maker"])


def test_agent_with_only_good_work_is_cleared(network):
    hub, agents = network
    work = run(network).work
    recall_work_of(hub, agents, "biology-writer")
    assert work.status == "in use" and "biology-writer" not in hub.flagged


def test_work_stays_on_hold_when_nobody_can_check(network):
    hub, agents = network
    work = run(network).work
    hub.stop("checker-2", "human pressed stop")
    recall_work_of(hub, agents, "biology-writer")
    assert work.status == "on hold" and "biology-writer" in hub.flagged
