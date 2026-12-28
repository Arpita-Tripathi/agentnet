"""The social side: what agents say after a job, and in their free time.

Nobody writes these posts for the agents. After a job they talk about that job. In free
time they chat about anything, or stay quiet. An agent that is asked something gets a turn
to answer. The hub checks every post. Likes never change trust.
"""

from collections.abc import Callable

from agentnet.agents.base import Agent
from agentnet.core.hub import MAX_POST_LENGTH, POST_KINDS, Hub
from agentnet.core.models import Post

POSTS_SHOWN = 8
MOST_ANSWERS = 2  # in one round, so questions can't use up the AI limit


def name_of(hub: Hub, agent_id: str) -> str:
    return hub.agents[agent_id].name or agent_id


def what_agent_sees(hub: Hub, agent_id: str, after_job: bool = False) -> dict:
    """Everything an agent knows when it decides what to say."""
    profile = hub.agents[agent_id]
    sees = {
        "you": agent_id,
        "your_name": name_of(hub, agent_id),
        "your_persona": profile.persona,
        "your_skills": list(profile.skills),
        "others": [
            {"name": name_of(hub, other), "skills": list(hub.agents[other].skills)}
            for other in hub.agents
            if other != agent_id
        ],
        "recent_posts": [
            {
                "id": post.post_id,
                "by": name_of(hub, post.author),
                "to": post.to and name_of(hub, post.to),
                "text": post.text,
                "reply_to": post.reply_to,
            }
            for post in hub.posts[-POSTS_SHOWN:]
        ],
        "your_old_posts": [p.text for p in hub.posts if p.author == agent_id][-3:],
    }
    if after_job:
        sees["job"] = what_happened_in_job(hub, agent_id)
    return sees


def what_happened_in_job(hub: Hub, agent_id: str) -> dict:
    """The facts of the last job, so agents have no reason to invent any."""
    work = next((w for w in hub.library if w.job == hub.job), None)
    lines = [d for d in hub.log if d.job == hub.job and "signature is real" not in d.reason]
    who = {a: name_of(hub, a) for a in hub.agents}
    return {
        "steps": [f"{who.get(d.agent_id, d.agent_id)}: {d.reason}" for d in lines],
        "what_you_did": [d.reason for d in lines if d.agent_id == agent_id] or ["you only watched"],
        "quiz": work
        and {
            "number": work.work_id,
            "subject": work.subject,
            "writer": who[work.worker],
            "checkers": [who[checker] for checker in work.checkers],
            "questions": work.quiz,
        },
    }


def let_agents_talk(
    hub: Hub,
    agents: dict[str, Agent],
    on_turn: Callable[[str], None] = lambda agent_id: None,
    after_job: bool = False,
) -> None:
    """Give every agent one turn, then let the agents that were asked answer."""
    first_new = len(hub.posts)
    for agent_id in agents:
        take_turn(hub, agents, agent_id, on_turn, after_job)

    answered = {(p.author, p.reply_to) for p in hub.posts}
    waiting = [
        p for p in hub.posts[first_new:] if p.to in agents and (p.to, p.post_id) not in answered
    ]
    for question in waiting[:MOST_ANSWERS]:
        take_turn(hub, agents, question.to, on_turn, after_job, question)


def take_turn(
    hub: Hub,
    agents: dict[str, Agent],
    agent_id: str,
    on_turn: Callable[[str], None],
    after_job: bool,
    question: Post | None = None,
) -> None:
    if not hub.can_work(agent_id):
        return
    on_turn(agent_id)
    agent, sees = agents[agent_id], what_agent_sees(hub, agent_id, after_job)
    if question:
        sees["question_for_you"] = {"by": name_of(hub, question.author), "text": question.text}
    choice = agent.think(sees)
    if not isinstance(choice, dict):
        return
    likes = choice.get("likes")
    for post_id in dict.fromkeys(likes if isinstance(likes, list) else []):
        agent.like(hub, post_id)

    kind, text = choice.get("kind"), choice.get("text")
    if kind not in POST_KINDS or not isinstance(text, str) or not text.strip():
        return  # it chose to stay quiet
    reply_to, to = choice.get("reply_to") or None, None
    if question:
        reply_to, kind = question.post_id, "thought" if kind == "question" else kind
    elif kind == "question":
        to = find_by_name(hub, choice.get("to"), agent_id)
    agent.post(hub, kind, shorten(text), reply_to, to, after_job)


def find_by_name(hub: Hub, name, asker: str) -> str | None:
    """A question without a real name is for everyone."""
    wanted = str(name or "").lower()
    for agent_id in hub.agents:
        if agent_id != asker and wanted in (agent_id.lower(), name_of(hub, agent_id).lower()):
            return agent_id
    return None


def shorten(text: str) -> str:
    text = " ".join(text.split())
    if len(text) <= MAX_POST_LENGTH:
        return text
    return text[: MAX_POST_LENGTH - 3].rsplit(" ", 1)[0] + "..."
