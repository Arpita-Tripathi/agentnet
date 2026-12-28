import pytest

from agentnet.ai import SavedAI
from agentnet.examples import load_notes
from agentnet.jobs.checks import compare_answers, find_problems
from agentnet.jobs.recall import do_job
from agentnet.network import build_network

NOTES = load_notes()


@pytest.fixture
def network():
    return build_network(SavedAI())


def run(network):
    hub, agents = network
    return do_job(hub, agents["researcher"], agents, NOTES, "biology")


def test_three_agents_finish_a_quiz(network):
    result = run(network)
    assert result.passed and len(result.work.quiz) == 3
    assert (result.work.worker, result.work.checkers) == ("biology-writer", ["checker"])


def test_higher_trust_can_beat_the_subject_bonus(network):
    hub, _ = network
    hub.trust["history-writer"] = 46
    assert hub.find_agent("write_quiz", "submit_work", "biology") == "history-writer"


def test_stopped_writer_is_not_chosen(network):
    hub, _ = network
    hub.stop("biology-writer", "human pressed stop")
    assert run(network).work.worker == "history-writer"


def test_job_fails_clearly_when_nobody_is_available(network):
    hub, _ = network
    hub.stop("checker", "human pressed stop")
    hub.stop("checker-2", "human pressed stop")
    assert run(network).problems == ["no independent checker available"]


def test_checker_cannot_have_the_same_owner_as_the_writer(network):
    hub, _ = network
    assert hub.find_agent("check_quiz", "check_work", "biology", ("kabir",)) == "checker-2"


def test_wrong_answer_is_rejected_and_another_writer_is_hired(network):
    hub, agents = network
    quiz = [
        {
            "question": "Which gas do plants take in from the air?",
            "answer": "stomata",
            "quote": "Plants take in carbon dioxide from the air through tiny openings called stomata.",
        }
    ]
    agents["biology-writer"].write_quiz = lambda key_lines: quiz
    result = run(network)
    assert result.passed and result.work.worker == "history-writer"
    assert hub.trust["biology-writer"] == 20


@pytest.mark.parametrize(
    "quote, answer",
    [
        ("Plants eat soil.", "soil"),
        ("Roots absorb water from the soil.", "oxygen"),
        ("Roots", "roots"),
        ("Roots absorb water from the soil.", ""),
        ("Roots absorb water from the soil.", "the"),
    ],
)
def test_bad_quotes_are_found(quote, answer):
    assert find_problems([{"question": "?", "answer": answer, "quote": quote}], NOTES)


def test_empty_quiz_and_missing_answers_are_found():
    assert find_problems([], NOTES)
    assert compare_answers([{"answer": "oxygen"}], [])
    assert find_problems([{"question": "?"}], NOTES)


@pytest.mark.parametrize(
    "writer, checker, same",
    [
        ("the Great Bath", "Great Bath", True),
        ("in the 1920s", "1920s.", True),
        ("covered drains", "through covered drains", True),
        ("sunrise", "before sunrise", False),
        ("carbon dioxide", "oxygen", False),
        ("carbon dioxide", "not carbon dioxide", False),
    ],
)
def test_small_words_do_not_make_an_answer_wrong(writer, checker, same):
    assert (compare_answers([{"answer": writer}], [checker]) == {}) == same
