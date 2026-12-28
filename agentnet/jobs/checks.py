"""Plain code checks on a quiz. No AI is used here."""

import re
import unicodedata

# Words that don't change what an answer means. Words like "not" or "before" do, so they stay.
SMALL_WORDS = set("a an the in on at by of to from through with for as into via about".split())


def clean(text: str) -> str:
    """Ignore capital letters, extra spaces, special characters and final punctuation."""
    text = unicodedata.normalize("NFKC", text)  # AI replies often use special spaces
    text = re.sub("[\u2010-\u2015\u2212]", "-", text)  # and special hyphens
    return " ".join(text.lower().split()).rstrip(" .,;:!?।")


def main_words(text: str) -> list[str]:
    """Drop small words, so "the Great Bath" and "Great Bath" are the same answer."""
    return [word for word in clean(text).split() if word not in SMALL_WORDS]


def pieces_of(notes: str) -> set[str]:
    """Everything that counts as a real quote: each full line and each full sentence."""
    pieces = set()
    for line in notes.splitlines():
        without_bullet = re.sub(r"^\s*([-*•]|\d+[.)])\s+", "", line)
        sentences = re.split(r"(?<=[.!?।])\s+", without_bullet)
        pieces.update(clean(piece) for piece in (line, without_bullet, *sentences))
    return pieces - {""}


def keep_real_lines(lines: list[str], notes: str) -> list[str]:
    """Drop every line that is not in the notes."""
    if not isinstance(lines, list):
        return []
    pieces = pieces_of(notes)
    return [line for line in lines if isinstance(line, str) and clean(line) in pieces]


def contains_answer(quote: str, answer: str) -> bool:
    """The answer must appear as whole words, so "ant" is not found in "plants"."""
    if not main_words(answer):
        return False
    return re.search(rf"(?<!\w){re.escape(clean(answer))}(?!\w)", clean(quote)) is not None


def has_all_parts(item) -> bool:
    return isinstance(item, dict) and all(
        isinstance(item.get(part), str) and item[part].strip()
        for part in ("question", "answer", "quote")
    )


def find_problems(quiz: list[dict], notes: str) -> list[str]:
    """Check that every quote is a real line and contains the answer."""
    if not isinstance(quiz, list) or not quiz:
        return ["this is not a quiz"]
    pieces = pieces_of(notes)
    asked = set()
    problems = []
    for number, item in enumerate(quiz, start=1):
        if not has_all_parts(item):
            problems.append(f"question {number}: a part is missing")
            continue
        if clean(item["question"]) in asked:
            problems.append(f"question {number}: same question again")
        elif clean(item["quote"]) not in pieces:
            problems.append(f"question {number}: quote is not in the notes")
        elif not contains_answer(item["quote"], item["answer"]):
            problems.append(f"question {number}: quote does not contain the answer")
        asked.add(clean(item["question"]))
    return problems


def compare_answers(quiz: list[dict], checker_answers: list[str]) -> dict[int, str]:
    """Find questions where the writer and the checker gave different answers."""
    if not isinstance(checker_answers, list) or len(quiz) != len(checker_answers):
        return {n: f"question {n}: not checked" for n in range(1, len(quiz) + 1)}
    return {
        number: f"question {number}: writer said {item['answer']}, checker said {answer}"
        for number, (item, answer) in enumerate(zip(quiz, checker_answers), start=1)
        if not isinstance(answer, str) or main_words(item["answer"]) != main_words(answer)
    }
