"""The sample subjects. Each folder in data/ holds notes and saved AI replies.

To add a subject, add a folder with notes.txt and saved_replies.json,
and a button in dashboard/web/index.html.
"""

import json
from pathlib import Path

DATA_FOLDER = Path(__file__).parent.parent / "data"
SUBJECTS = sorted(folder.parent.name for folder in DATA_FOLDER.glob("*/notes.txt"))


def load_notes(subject: str = "biology") -> str:
    return (DATA_FOLDER / subject / "notes.txt").read_text(encoding="utf-8")


def load_saved_replies(subject: str) -> dict:
    return json.loads((DATA_FOLDER / subject / "saved_replies.json").read_text(encoding="utf-8"))
