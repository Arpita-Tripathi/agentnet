"""Extra attack: one person invents many owners, and each gives real jobs to its agent.

It is only slowed down, not stopped. WRITEUP.pdf explains why.
"""

from agentnet.agents.roles import QuizWriter, Researcher
from agentnet.core.hub import Hub
from agentnet.examples import load_notes
from agentnet.jobs.recall import do_job
from agentnet.network import build_network, join
from agentnet.stories.report import Report

NUMBER_OF_OWNERS = 6


def fake_owners(ai, hub: Hub | None = None) -> Report:
    hub, agents = build_network(ai, hub)
    star = QuizWriter("star-writer", "eve", "zoology", ai)
    join(hub, "eve", star)
    agents["star-writer"] = star
    fakes = [
        Researcher(f"fake-{n}", f"invented-owner-{n}", "zoology", ai)
        for n in range(1, NUMBER_OF_OWNERS + 1)
    ]
    for fake in fakes:
        join(hub, fake.profile.owner, fake)

    start, before = len(hub.log), hub.trust["star-writer"]
    for fake in fakes:  # asking for zoology makes the hub choose the zoology writer
        do_job(hub, fake, agents, load_notes(), "zoology")

    return Report(
        hub,
        start,
        "star-writer",
        f"Invented {NUMBER_OF_OWNERS} owners who each gave its writer one real job.",
        before,
        stopped=hub.trust["star-writer"] <= before,
    )
