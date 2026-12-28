"""The kinds of agent. Each one does a single job."""

from agentnet.agents.base import Agent
from agentnet.core.hub import Hub
from agentnet.core.models import Decision, Message


class Researcher(Agent):
    skills = ("research",)
    permissions = ("request_work",)

    def pick_key_lines(self, notes: str) -> list[str]:
        return self.ai.pick_key_lines(notes)


class QuizWriter(Agent):
    skills = ("write_quiz",)
    permissions = ("submit_work",)

    def write_quiz(self, key_lines: list[str]) -> list[dict]:
        return self.ai.write_quiz(key_lines)


class Checker(Agent):
    skills = ("check_quiz",)
    permissions = ("check_work",)

    def answer_questions(self, questions: list[dict]) -> list[str]:
        """Answer each question. The writer's answers are not given."""
        return self.ai.answer_questions(questions)


class TestMaker(Agent):
    """Builds a test paper from finished quizzes."""

    skills = ("make_test",)
    permissions = ("use_work",)

    def use(self, hub: Hub, work_id: int) -> Decision:
        message = Message(self.profile.agent_id, "use_work", {"work_id": work_id})
        return hub.use_work(message, message.signed_by(self.keys))
