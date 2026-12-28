"""Every sample subject, and notes that are written in messier ways."""

import httpx
import pytest
from groq import APIStatusError, RateLimitError

from agentnet.ai import AIError, GroqAI, SavedAI
from agentnet.dashboard.server import WEB_FOLDER
from agentnet.examples import SUBJECTS, load_notes, load_saved_replies
from agentnet.jobs.checks import compare_answers, find_problems
from agentnet.jobs.recall import do_job, recall_work_of
from agentnet.network import build_network

LINE = "Plants make their own food."


def item(answer="food", question="What do plants make?", quote=LINE):
    return {"question": question, "answer": answer, "quote": quote}


def run(ai, notes, subject):
    hub, agents = build_network(ai)
    return hub, agents, do_job(hub, agents["researcher"], agents, notes, subject)


@pytest.mark.parametrize("subject", SUBJECTS)
def test_every_subject_makes_a_quiz_and_survives_recall(subject):
    hub, agents, result = run(SavedAI(), load_notes(subject), subject)
    assert result.passed and result.work.quiz == load_saved_replies(subject)["quiz"]
    assert set(hub.trust.values()) == {30, 33}  # nobody honest lost points
    recall_work_of(hub, agents, result.work.worker)
    assert result.work.status == "in use"


@pytest.mark.parametrize("subject", SUBJECTS)
def test_a_wrong_answer_is_caught_in_every_subject(subject):
    quiz = load_saved_replies(subject)["quiz"]
    first_word = quiz[0]["quote"].split()[0]  # it is in the quote, so only a checker can object
    hub, agents = build_network(SavedAI())
    writer = hub.find_agent("write_quiz", "submit_work", subject)
    agents[writer].write_quiz = lambda _: [
        {**quiz[0], "answer": f"{first_word} {quiz[0]['quote'].split()[1]}"}
    ]
    result = do_job(hub, agents["researcher"], agents, load_notes(subject), subject)
    assert result.passed and result.work.worker != writer
    assert hub.trust[writer] == 20


def test_dashboard_has_a_button_for_every_subject():
    page = (WEB_FOLDER / "index.html").read_text(encoding="utf-8")
    assert all(f'data-subject="{subject}"' in page for subject in SUBJECTS)


@pytest.mark.parametrize(
    "notes",
    [
        f"- {LINE}",
        f"* {LINE}",
        f"• {LINE}",
        f"2. {LINE}",
        f"First line. {LINE} Last line.",
    ],
)
def test_bullets_and_paragraphs_are_real_quotes(notes):
    assert find_problems([item()], notes) == []


def test_hindi_notes_work():
    line = "जड़ें मिट्टी से पानी सोखती हैं।"
    assert find_problems([item("पानी", "जड़ें क्या सोखती हैं?", line)], line) == []


@pytest.mark.parametrize(
    "quiz",
    [
        [item("ant")],  # only part of the word "plants"
        [item(), item()],
        [item(question=" ")],
    ],
)
def test_poor_quizzes_are_found(quiz):
    assert find_problems(quiz, LINE)


def test_final_punctuation_does_not_change_an_answer():
    assert compare_answers([{"answer": "food"}], ["Food!"]) == {}
    assert compare_answers([{"answer": "about 24 hours"}], ["24 hours"]) == {}


class BadResearchAI(SavedAI):
    def __init__(self, lines):
        super().__init__()
        self.lines = lines

    def pick_key_lines(self, notes):
        return self.lines


@pytest.mark.parametrize("lines", [["Plants eat soil."], [], None, [None]])
def test_writers_are_not_blamed_for_a_bad_researcher(lines):
    hub, _, result = run(BadResearchAI(lines), load_notes(), "biology")
    assert not result.passed and set(hub.trust.values()) == {30}


def test_one_invented_line_is_left_out_and_the_job_goes_on():
    lines = SavedAI().replies["biology"]["key_lines"]
    _, _, result = run(BadResearchAI([*lines, "Plants eat soil."]), load_notes(), "biology")
    assert result.passed


@pytest.mark.parametrize("error_type, code", [(RateLimitError, 429), (APIStatusError, 500)])
def test_groq_errors_do_not_show_account_details(error_type, code):
    ai = GroqAI("made-up-key")

    def fail(**_):
        response = httpx.Response(code, request=httpx.Request("POST", "https://example.com"))
        raise error_type("limit reached for org_secret", response=response, body=None)

    ai.client.chat.completions.create = fail
    with pytest.raises(AIError) as caught:
        ai.pick_key_lines("notes")
    assert "org_secret" not in str(caught.value)
