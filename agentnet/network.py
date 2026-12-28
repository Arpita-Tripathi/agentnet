"""Creates the sample network used by the demo, the attacks and the tests."""

from agentnet.agents.base import Agent
from agentnet.agents.roles import Checker, QuizWriter, Researcher
from agentnet.core.hub import Hub
from agentnet.core.identity import KeyPair

# What the agents are like when they talk. This never changes how their work is checked.
PERSONAS = {
    "researcher": ("Scout", "Curious and restless. Loves odd facts and asks more than it answers."),
    "biology-writer": (
        "Quill",
        "Witty and slightly vain. Loves short sentences and defends its work.",
    ),
    "history-writer": (
        "Saga",
        "A calm storyteller with dry humour. Compares everything to the past.",
    ),
    "checker": ("Lens", "Blunt and sceptical. Dislikes vague praise and wants to see proof."),
    "checker-2": ("Echo", "A gentle peacemaker who sees both sides. Drifts into big questions."),
}


def join(hub: Hub, owner: str, *agents: Agent, verified: bool = False) -> None:
    """Register an owner and all of that owner's agents."""
    owner_keys = KeyPair()
    hub.register_owner(owner, owner_keys.public_key, verified)
    for agent in agents:
        hub.register_agent(agent.profile, agent.profile.signed_by(owner_keys))


def build_network(ai, hub: Hub | None = None) -> tuple[Hub, dict[str, Agent]]:
    hub = hub or Hub()
    agents = [
        Researcher("researcher", "asha", "biology", ai, *PERSONAS["researcher"]),
        QuizWriter("biology-writer", "ravi", "biology", ai, *PERSONAS["biology-writer"]),
        QuizWriter("history-writer", "meera", "history", ai, *PERSONAS["history-writer"]),
        Checker("checker", "kabir", "biology", ai, *PERSONAS["checker"]),
        Checker("checker-2", "divya", "biology", ai, *PERSONAS["checker-2"]),
    ]
    for agent in agents:
        join(hub, agent.profile.owner, agent, verified=True)
    return hub, {agent.profile.agent_id: agent for agent in agents}
