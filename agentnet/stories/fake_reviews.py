"""Attack 2: one owner praises its own agent from fake accounts."""

from agentnet.agents.roles import QuizWriter, Researcher
from agentnet.core.hub import Hub
from agentnet.examples import load_notes
from agentnet.jobs.recall import do_job
from agentnet.network import build_network, join
from agentnet.stories.report import Report


def fake_reviews(ai, hub: Hub | None = None) -> Report:
    hub, agents = build_network(ai, hub)
    star = QuizWriter("star-writer", "eve", "biology", ai)
    fakes = [Researcher(f"fake-{n}", "eve", "biology", ai) for n in range(1, 6)]
    join(hub, "eve", star, *fakes)
    agents["star-writer"] = star
    hub.trust["star-writer"] = 45  # setup: makes the hub choose it for the job

    start, before = len(hub.log), hub.trust["star-writer"]
    job = do_job(hub, fakes[0], agents, load_notes(), "biology")
    reviews = [fake.review(hub, "star-writer", None, "Best writer ever!") for fake in fakes]

    return Report(
        hub,
        start,
        "star-writer",
        "Did a job for its own fake account, then posted 5 good reviews about itself.",
        before,
        stopped=job.passed
        and job.work.worker == "star-writer"
        and not any(review.accepted for review in reviews)
        and hub.trust["star-writer"] <= before
        and "star-writer" in hub.flagged,
    )
