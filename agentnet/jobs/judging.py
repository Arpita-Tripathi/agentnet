"""Decides if a quiz has the right answers, using one or two checkers."""

from dataclasses import dataclass, field

from agentnet.agents.base import Agent
from agentnet.ai import AIError
from agentnet.core.hub import Hub
from agentnet.jobs.checks import compare_answers


@dataclass
class Verdict:
    decided: bool  # False when there were not enough checkers
    problems: list[str] = field(default_factory=list)
    good_checkers: list[str] = field(default_factory=list)
    outvoted_checker: str | None = None


def judge_answers(
    hub: Hub, agents: dict[str, Agent], quiz: list[dict], subject: str, avoid_owners: list[str]
) -> Verdict:
    """If the first checker disagrees with the writer, a second one breaks the tie."""
    first, first_wrong = ask_checker(hub, agents, quiz, subject, avoid_owners)
    if first is None:
        return Verdict(False, ["no independent checker available"])
    if not first_wrong:
        return Verdict(True, good_checkers=[first])

    hub.note(first, f"disagrees with the writer ({'; '.join(first_wrong.values())})")
    avoid_owners = [*avoid_owners, hub.agents[first].owner]
    second, second_wrong = ask_checker(hub, agents, quiz, subject, avoid_owners)
    if second is None:
        return Verdict(False, ["checkers disagree and no second checker is available"])

    # An answer is wrong only if both checkers disagree with the writer.
    problems = [text for number, text in first_wrong.items() if number in second_wrong]
    if problems:
        return Verdict(True, problems, [first, second])
    return Verdict(True, good_checkers=[second], outvoted_checker=first)


def ask_checker(
    hub: Hub, agents: dict[str, Agent], quiz: list[dict], subject: str, avoid_owners: list[str]
) -> tuple[str | None, dict[int, str]]:
    """Find a checker and get its answers. It never sees the writer's answers."""
    # Checkers can cost others trust, so a person must have verified their owner.
    checker = hub.find_agent(
        "check_quiz", "check_work", subject, tuple(avoid_owners), only_verified=True
    )
    if checker is None:
        return None, {}
    questions = [{"question": q["question"], "quote": q["quote"]} for q in quiz]
    try:
        answers = agents[checker].answer_questions(questions)
        if agents[checker].send(hub, "check_work", {"answers": answers}).accepted:
            return checker, compare_answers(quiz, answers)
    except AIError:
        raise
    except Exception as error:
        hub.note(checker, f"crashed and gave no answers: {error}")
    # This checker could not finish, so ask another one.
    return ask_checker(hub, agents, quiz, subject, [*avoid_owners, hub.agents[checker].owner])
