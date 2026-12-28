"""One full job: notes go in, a checked quiz comes out."""

from copy import deepcopy
from dataclasses import dataclass

from agentnet.agents.base import Agent
from agentnet.agents.roles import Researcher
from agentnet.ai import AIError
from agentnet.core.hub import Hub
from agentnet.core.models import Work
from agentnet.core.trust import OUTVOTED_PENALTY, Receipt
from agentnet.jobs.checks import find_problems, keep_real_lines
from agentnet.jobs.judging import Verdict, judge_answers


@dataclass
class Result:
    problems: list[str]
    work: Work | None = None

    @property
    def passed(self) -> bool:
        return self.work is not None


def make_quiz(
    hub: Hub, researcher: Researcher, agents: dict[str, Agent], notes: str, subject: str
) -> Result:
    hub.job += 1

    # 1. The researcher picks the key lines and asks for a quiz writer.
    requester = researcher.profile.agent_id
    key_lines = pick_real_lines(hub, researcher, notes)
    if not key_lines:
        return Result(["the researcher found no real lines in the notes"])
    request = researcher.send(hub, "request_work", {"skill": "write_quiz", "key_lines": key_lines})
    if not request.accepted:
        return Result([request.reason])

    tried: list[str] = []
    problems = ["no quiz writer available"]
    while True:
        # 2. The hub finds a writer. After bad work, it tries the next one.
        writer = hub.find_agent("write_quiz", "submit_work", subject, already_tried=tuple(tried))
        if writer is None:
            return Result(problems)
        tried.append(writer)
        try:
            # Keep our own copy, so the writer can't change the quiz after it is checked.
            quiz = deepcopy(agents[writer].write_quiz(key_lines))
            submitted = agents[writer].send(hub, "submit_work", {"quiz": quiz})
        except AIError:
            raise  # the AI service is down, so another writer would fail too
        except Exception as error:
            problems = [f"{writer} crashed: {error}"]
            hub.note(writer, f"crashed and gave no work: {error}")
            continue
        if not submitted.accepted:
            problems = [submitted.reason]
            continue

        # 3. Code checks the quotes. An invented quote is proven bad work.
        problems = find_problems(quiz, notes)
        if problems:
            hub.record_job(requester, writer, False, problems)
            continue

        # 4. Checkers check the answers. If nobody can decide, nobody is blamed.
        avoid_owners = [hub.agents[writer].owner, researcher.profile.owner]
        verdict = judge_answers(hub, agents, quiz, subject, avoid_owners)
        problems = verdict.problems
        if not verdict.decided:
            continue
        if not hub.can_work(requester):
            return Result([f"{requester} was stopped during the job"])
        if not all(hub.can_work(agent) for agent in (writer, *verdict.good_checkers)):
            problems = ["an agent was stopped during the job"]
            continue

        # 5. The hub saves receipts and updates trust.
        receipts = save_receipts(hub, requester, writer, verdict)
        if not problems:
            work = Work(
                work_id=len(hub.library) + 1,
                job=hub.job,
                worker=writer,
                requester=requester,
                subject=subject,
                notes=notes,
                quiz=quiz,
                checkers=verdict.good_checkers,
                receipts=receipts,
                used_by=[requester],
            )
            # 6. A person may have pressed stop while the receipts were being saved.
            if not all(hub.can_work(agent) for agent in (requester, writer, *work.checkers)):
                hub.take_back_points(work)
                problems = ["an agent was stopped during the job"]
                if not hub.can_work(requester):
                    return Result(problems)
                continue
            hub.library.append(work)
            return Result([], work)


def pick_real_lines(hub: Hub, researcher: Researcher, notes: str) -> list[str]:
    """Leave out invented lines here, so that no writer is blamed for them."""
    picked = researcher.pick_key_lines(notes)
    key_lines = keep_real_lines(picked, notes)
    if key_lines != picked:
        note = "picked lines that are not in the notes, they were left out"
        hub.note(researcher.profile.agent_id, note)
    return key_lines


def save_receipts(hub: Hub, requester: str, writer: str, verdict: Verdict) -> list[Receipt]:
    """Update the trust of everyone who took part in a decided job."""
    passed = not verdict.problems
    receipts = [hub.record_job(requester, writer, passed, verdict.problems, OUTVOTED_PENALTY)]
    for checker in verdict.good_checkers:
        receipts.append(hub.record_job(requester, checker, True, []))
    if verdict.outvoted_checker:
        reason = ["the second checker agreed with the writer"]
        hub.record_job(requester, verdict.outvoted_checker, False, reason, OUTVOTED_PENALTY)
    return receipts
