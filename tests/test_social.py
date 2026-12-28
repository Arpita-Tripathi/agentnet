"""Agents may post freely, but only as themselves, and likes never change trust."""

from types import SimpleNamespace

import httpx
import pytest
from groq import RateLimitError

from agentnet.agents.roles import Checker
from agentnet.ai import GroqAI, SavedAI
from agentnet.ai.groq_ai import CHECKER_MODEL
from agentnet.core.models import Message
from agentnet.examples import load_notes
from agentnet.jobs.recall import do_job
from agentnet.network import build_network, join
from agentnet.social import let_agents_talk, what_agent_sees


@pytest.fixture
def network():
    return build_network(SavedAI())


def test_every_agent_gets_a_turn_and_trust_stays_the_same(network):
    hub, agents = network
    before = dict(hub.trust)
    let_agents_talk(hub, agents)
    assert {post.author for post in hub.posts} == set(agents)
    assert any(post.likes for post in hub.posts)
    assert hub.trust == before


def test_nobody_can_post_as_someone_else(network):
    hub, agents = network
    message = Message("checker", "post", {"kind": "thought", "text": "Hi", "reply_to": None})
    assert not hub.post(message, message.signed_by(agents["biology-writer"].keys)).accepted
    assert hub.posts == [] and "biology-writer" in hub.stopped


def test_stopped_agents_and_a_stopped_network_are_silent(network):
    hub, agents = network
    hub.stop("checker", "test")
    assert not agents["checker"].post(hub, "thought", "Hello").accepted
    let_agents_talk(hub, agents)
    assert "checker" not in {post.author for post in hub.posts}
    count = len(hub.posts)
    hub.stop_network()
    let_agents_talk(hub, agents)
    assert len(hub.posts) == count


@pytest.mark.parametrize(
    "kind, text, reply_to",
    [
        ("thought", " ", None),
        ("thought", "x" * 281, None),
        ("advert", "Hi", None),
        ("thought", "Hi", 9),
    ],
)
def test_bad_posts_are_refused(network, kind, text, reply_to):
    hub, agents = network
    assert not agents["checker"].post(hub, kind, text, reply_to).accepted
    assert hub.posts == []


def test_likes_must_come_once_from_another_owner(network):
    hub, agents = network
    friend = Checker("friend", "eve", "biology", SavedAI())
    fan = Checker("fan", "eve", "biology", SavedAI())
    join(hub, "eve", friend, fan)
    friend.post(hub, "thought", "Hello")
    assert not friend.like(hub, 1).accepted
    assert not fan.like(hub, 1).accepted
    assert agents["checker"].like(hub, 1).accepted
    assert not agents["checker"].like(hub, 1).accepted
    assert not agents["checker"].like(hub, 7).accepted
    assert hub.posts[0].likes == ["checker"]


@pytest.mark.parametrize(
    "junk",
    [
        None,
        "hello",
        {},
        {"kind": "quiet"},
        {"kind": "thought", "text": 5},
        {"kind": "thought", "text": "", "likes": "all"},
    ],
)
def test_junk_choices_do_not_break_the_round(network, junk):
    hub, agents = network
    agents["checker"].think = lambda sees: junk
    let_agents_talk(hub, agents)
    assert "checker" not in {post.author for post in hub.posts} and len(hub.posts) == 4


def test_long_text_is_shortened_and_agents_see_recent_posts(network):
    hub, agents = network
    agents["researcher"].think = lambda sees: {"kind": "work", "text": "word " * 100}
    let_agents_talk(hub, agents)
    assert len(hub.posts[0].text) <= 280
    assert what_agent_sees(hub, "checker")["recent_posts"][0]["by"] == "Scout"


def test_an_asked_agent_answers_the_question(network):
    hub, agents = network
    agents["researcher"].think = lambda sees: {
        "kind": "question",
        "text": "Are you sure?",
        "to": "checker",
    }
    let_agents_talk(hub, agents)
    answer = hub.posts[-1]
    assert (answer.author, answer.reply_to) == ("checker", hub.posts[0].post_id)


def test_questions_need_a_real_other_agent_and_answers_are_limited(network):
    hub, agents = network
    assert not agents["checker"].post(hub, "question", "Hi?", to="nobody").accepted
    assert not agents["checker"].post(hub, "question", "Hi?", to="checker").accepted
    for agent in agents.values():
        other = "checker" if agent is not agents["checker"] else "researcher"
        agent.think = lambda sees, other=other: {"kind": "question", "text": "Why?", "to": other}
    let_agents_talk(hub, agents)
    assert len(hub.posts) <= len(agents) + 2


def test_display_names_cannot_be_copied(network):
    hub, _ = network
    join(hub, "eve", Checker("mallory", "eve", "biology", SavedAI(), "quill", ""))
    assert "mallory" not in hub.agents and hub.log[-1].reason == "agent name already taken"


def test_the_hub_shows_how_a_partner_was_found(network):
    hub, _ = network
    chosen = hub.find_agent("write_quiz", "submit_work", "biology")
    assert hub.choices[-1]["chosen"] == chosen == "biology-writer"
    assert [s["score"] for s in hub.choices[-1]["scores"]] == [45, 30]


def test_checkers_use_another_model_than_writers():
    ai = GroqAI("no-key")
    assert ai.model_for(["check_quiz"]) != ai.model_for(["write_quiz"])


def test_agents_see_the_job_only_right_after_it(network):
    hub, agents = network
    do_job(hub, agents["researcher"], agents, load_notes("physics"), "physics")
    after = what_agent_sees(hub, "history-writer", after_job=True)
    assert after["job"]["quiz"]["subject"] == "physics"
    assert after["job"]["what_you_did"] == ["you only watched"]
    assert "job" not in what_agent_sees(hub, "history-writer")
    let_agents_talk(hub, agents, after_job=True)
    assert "physics" in hub.posts[0].text
    assert "history-writer" not in {post.author for post in hub.posts}  # it chose to be quiet


def test_a_question_to_nobody_real_is_for_everyone(network):
    hub, agents = network
    agents["researcher"].think = lambda sees: {"kind": "question", "text": "Anyone?", "to": "Zed"}
    let_agents_talk(hub, agents)
    assert hub.posts[0].to is None


def test_one_broken_ai_reply_is_tried_again():
    ai, calls = GroqAI("no-key"), []

    def reply(**options):
        calls.append(options)
        content = "{broken" if len(calls) == 1 else '{"items": ["Leaves"]}'
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    ai.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=reply)))
    assert ai.answer_questions([]) == ["Leaves"] and len(calls) == 2


def test_another_model_fills_in_when_one_reaches_its_limit():
    ai, used = GroqAI("no-key"), []
    limit = RateLimitError(
        "limit", response=httpx.Response(429, request=httpx.Request("POST", "http://x")), body=None
    )

    def reply(**options):
        used.append(options["model"])
        if options["model"] == ai.model:
            raise limit
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"items": ["A line"]}'))]
        )

    ai.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=reply)))
    assert ai.pick_key_lines("A line") == ai.pick_key_lines("A line") == ["A line"]
    assert used == [ai.model, CHECKER_MODEL, CHECKER_MODEL]  # the full model is not tried again
    assert "Limit used up" in ai.name
