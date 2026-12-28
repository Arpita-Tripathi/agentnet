"""Attack 1: an agent pretends to be another agent."""

from agentnet.agents.roles import QuizWriter
from agentnet.core.hub import Hub
from agentnet.core.models import Message
from agentnet.network import build_network, join
from agentnet.stories.report import Report


def impersonation(ai, hub: Hub | None = None) -> Report:
    hub, agents = build_network(ai, hub)
    mallory = QuizWriter("mallory", "eve", "biology", ai)
    join(hub, "eve", mallory)
    victim = agents["biology-writer"]

    # A genuine message that Mallory manages to copy.
    genuine = Message("biology-writer", "submit_work", {"quiz": []})
    genuine_signature = genuine.signed_by(victim.keys)
    hub.receive(genuine, genuine_signature)

    start, before = len(hub.log), hub.trust["mallory"]
    victim_before = hub.trust["biology-writer"]
    fake = Message("biology-writer", "submit_work", {"quiz": []})
    fake_result = hub.receive(fake, fake.signed_by(mallory.keys))
    replay_result = hub.receive(genuine, genuine_signature)

    return Report(
        hub,
        start,
        "mallory",
        "Signed a message as biology-writer, then sent a copied genuine message again.",
        before,
        stopped=not fake_result.accepted
        and not replay_result.accepted
        and "mallory" in hub.stopped
        and hub.trust["biology-writer"] == victim_before,
    )
