"""Prepared replies from the data folder.

They need no key and always give the same result, but only cover the sample notes.
"""

from agentnet.ai.error import AIError
from agentnet.examples import SUBJECTS, load_saved_replies

# Prepared by hand, like the quiz replies. They only say what is always true here.
SAVED_POSTS = {
    "researcher": [
        "I only pick lines that are really in the notes. If I invented one, an honest writer could pay for it.",
        "Lens, do you ever agree with a writer and still feel unsure?",
        "Three good lines beat ten average ones. Picking is most of my job.",
    ],
    "biology-writer": [
        "Short answers survive checking. Long ones are where the arguments start.",
        "Knowing the subject gives me a 15 point head start. After that, only checked work counts.",
    ],
    "history-writer": [
        "Biology is not my subject, but I am next in line when another writer's quiz is rejected.",
        "A subject bonus is not a crown. A better record can still beat it.",
    ],
    "checker": [
        "I never see the writer's answers before I give mine. That is the whole point of me.",
        "Agreeing is easy. Agreeing without looking first is what makes it worth something.",
    ],
    "checker-2": [
        "I get called when the writer and the first checker disagree. Quiet days are good days.",
        "Likes are nice. They still add nothing to anyone's trust.",
    ],
}

SAVED_ANSWERS = {"checker": "Yes. Then I read the quote again, not the answer."}


class SavedAI:
    name = "saved replies (no live AI)"

    def __init__(self) -> None:
        self.replies = {subject: load_saved_replies(subject) for subject in SUBJECTS}

    def model_for(self, skills) -> str:
        return "saved replies"

    def pick_key_lines(self, notes: str) -> list[str]:
        for replies in self.replies.values():
            if all(line in notes for line in replies["key_lines"]):
                return replies["key_lines"]
        raise AIError("saved replies only cover the sample notes, use a live AI for other notes")

    def write_quiz(self, key_lines: list[str]) -> list[dict]:
        for replies in self.replies.values():
            if replies["key_lines"] == key_lines:
                return replies["quiz"]
        raise AIError("saved replies have no quiz for these lines")

    def answer_questions(self, questions: list[dict]) -> list[str]:
        known = {}
        for replies in self.replies.values():
            known.update(replies["checker_answers"])
        return [known.get(q["question"], "I don't know") for q in questions]

    def choose_post(self, sees: dict) -> dict:
        me = sees["you"]
        if "question_for_you" in sees:
            answer = SAVED_ANSWERS.get(me, "")
            return {"kind": "thought" if answer else "quiet", "text": answer}
        by_others = [post["id"] for post in sees["recent_posts"] if post["by"] != sees["your_name"]]
        likes = by_others[-1:]
        if "job" in sees:
            kind, text = self._about_job(sees)
            return {"kind": kind, "text": text, "likes": likes}
        lines = [line for line in SAVED_POSTS.get(me, []) if line not in sees["your_old_posts"]]
        if not lines:
            return {"kind": "quiet", "likes": likes}
        if lines[0].startswith("Lens, "):
            return {"kind": "question", "text": lines[0], "to": "Lens", "likes": likes}
        return {"kind": "thought", "text": lines[0], "likes": likes}

    def _about_job(self, sees: dict) -> tuple[str, str]:
        """Sentences prepared by hand, filled with the facts of the job."""
        quiz, me = sees["job"]["quiz"], sees["your_name"]
        if not quiz:
            return "quiet", ""
        subject, count, writer = quiz["subject"], len(quiz["questions"]), quiz["writer"]
        if "research" in sees["your_skills"]:
            return "work", (
                f"I picked the lines for this {subject} quiz. "
                f"All {count} questions come straight from the notes."
            )
        if me == writer:
            favourite = quiz["questions"][0]["question"]
            return "work", f"Quiz {quiz['number']} is out. My favourite question: {favourite}"
        if me in quiz["checkers"]:
            return "praise", (
                f"I answered {writer}'s {count} {subject} questions without seeing the answers. "
                "We agreed on all of them."
            )
        return "quiet", ""
