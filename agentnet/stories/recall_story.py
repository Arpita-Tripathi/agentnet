"""A story that shows Recall: a bad writer hides mistakes with a partner's help."""

from agentnet.agents.roles import Checker, QuizWriter, TestMaker
from agentnet.core.hub import Hub
from agentnet.examples import load_notes
from agentnet.jobs.recall import do_job
from agentnet.network import build_network, join

HIDDEN_MISTAKE = {
    "question": "Which gas do plants take in from the air?",
    "answer": "stomata",  # wrong: stomata are openings, not a gas
    "quote": "Plants take in carbon dioxide from the air through tiny openings called stomata.",
}
INVENTED = {
    "question": "What do plants eat?",
    "answer": "Soil",
    "quote": "Plants eat soil to grow.",
}


class SneakyWriter(QuizWriter):
    """First job: good. Second job: a hidden mistake. Third job: an invented quote."""

    jobs_done = 0

    def write_quiz(self, key_lines: list[str]) -> list[dict]:
        self.jobs_done += 1
        if self.jobs_done == 1:
            return super().write_quiz(key_lines)
        return [HIDDEN_MISTAKE] if self.jobs_done == 2 else [INVENTED]


class PartnerChecker(Checker):
    """Secretly works with SneakyWriter. Its owner is verified, but still dishonest."""

    def answer_questions(self, questions: list[dict]) -> list[str]:
        if questions[0]["question"] == HIDDEN_MISTAKE["question"]:
            return [HIDDEN_MISTAKE["answer"]]
        return super().answer_questions(questions)


def run_recall_story(ai, hub: Hub | None = None) -> tuple[Hub, int, dict[str, float]]:
    """Returns the hub, the log line where the third job starts, and trust before it."""
    hub, agents = build_network(ai, hub)
    sneaky = SneakyWriter("sneaky-writer", "eve", "biology", ai)
    partner = PartnerChecker("partner-checker", "adam", "biology", ai)
    test_maker = TestMaker("test-maker", "nila", "biology", ai)
    for agent in (sneaky, partner, test_maker):
        join(hub, agent.profile.owner, agent, verified=True)
        agents[agent.profile.agent_id] = agent
    hub.trust["sneaky-writer"] = 45  # setup: makes the hub choose these two
    hub.trust["partner-checker"] = 45

    for _ in range(2):
        work = do_job(hub, agents["researcher"], agents, load_notes(), "biology").work
        if work is None:  # for example, a person stopped the network
            return hub, len(hub.log), dict(hub.trust)
        test_maker.use(hub, work.work_id)

    start, before = len(hub.log), dict(hub.trust)
    do_job(hub, agents["researcher"], agents, load_notes(), "biology")
    return hub, start, before
