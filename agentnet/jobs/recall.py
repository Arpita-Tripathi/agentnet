"""Recall: when an agent is caught, its earlier work is called back and checked again.

The idea comes from product recalls, and from the Airlock paper (arXiv 2611.06727).
"""

from agentnet.agents.base import Agent
from agentnet.agents.roles import Researcher
from agentnet.core.hub import Hub
from agentnet.core.models import Work
from agentnet.core.trust import OUTVOTED_PENALTY
from agentnet.jobs.checks import find_problems
from agentnet.jobs.judging import judge_answers
from agentnet.jobs.teamwork import Result, make_quiz


def do_job(
    hub: Hub, researcher: Researcher, agents: dict[str, Agent], notes: str, subject: str
) -> Result:
    """Make a quiz, then recall the earlier work of anyone who was caught."""
    result = make_quiz(hub, researcher, agents, notes, subject)
    while hub.waiting_for_recall:
        recall_work_of(hub, agents, hub.waiting_for_recall.pop(0))
    return result


def recall_work_of(hub: Hub, agents: dict[str, Agent], bad_agent: str) -> None:
    works = [w for w in hub.library if w.worker == bad_agent and w.status == "in use"]
    if not works:
        return

    # 1. The agent gets no new jobs, and all its work is put on hold.
    hub.flagged[bad_agent] = "its earlier work is being checked again"
    for work in works:
        work.status = "on hold"
        hub.tell_users(work, f"stop using quiz {work.work_id}, it is being checked again")

    # 2. Each work is checked again.
    for work in works:
        check_again(hub, agents, work)

    # 3. More bad work means the agent is stopped. No bad work clears it.
    if any(work.status == "removed" for work in works):
        hub.stop(bad_agent, "recall found more bad work")
    elif all(work.status == "in use" for work in works):
        hub.flagged.pop(bad_agent, None)  # a person may have cleared it already


def check_again(hub: Hub, agents: dict[str, Agent], work: Work) -> None:
    """Use checkers who have no link to the writer or to the first check."""
    people = [work.worker, work.requester, *work.checkers]
    avoid_owners = [hub.agents[agent_id].owner for agent_id in people]
    problems = find_problems(work.quiz, work.notes)
    if not problems:
        verdict = judge_answers(hub, agents, work.quiz, work.subject, avoid_owners)
        if not verdict.decided:
            hub.note("hub", f"quiz {work.work_id} stays on hold, a person must decide")
            return
        problems = verdict.problems

    if not problems:
        work.status = "in use"
        hub.tell_users(work, f"quiz {work.work_id} is good, you can use it again")
        return

    work.status = "removed"
    hub.take_back_points(work)
    for checker in work.checkers:
        reason = [f"approved bad quiz {work.work_id}"]
        hub.record_job(work.requester, checker, False, reason, OUTVOTED_PENALTY)
        hub.flagged[checker] = reason[0]  # no new jobs until a person clears it
    redo(hub, agents, work)


def redo(hub: Hub, agents: dict[str, Agent], old: Work) -> None:
    """Make the quiz again with another writer and give it to everyone who used it."""
    new = make_quiz(hub, agents[old.requester], agents, old.notes, old.subject).work
    if new is None:
        hub.tell_users(old, f"quiz {old.work_id} was removed, no replacement yet")
        return
    new.used_by = list(old.used_by)
    hub.tell_users(old, f"quiz {old.work_id} was removed, use quiz {new.work_id} instead")
