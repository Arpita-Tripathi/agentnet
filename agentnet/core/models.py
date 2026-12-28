"""Plain records: what agents send to the hub, and what the hub keeps."""

import time
import uuid
from dataclasses import asdict, dataclass, field

from agentnet.core.identity import KeyPair
from agentnet.core.trust import Receipt


@dataclass(frozen=True)
class Profile:
    """An agent's ID card. Its owner signs it."""

    agent_id: str
    owner: str
    skills: tuple[str, ...]
    permissions: tuple[str, ...]
    public_key: str
    name: str = ""  # what others call it. The agent ID is what counts.
    persona: str = ""

    def signed_by(self, owner_keys: KeyPair) -> str:
        return owner_keys.sign(asdict(self))


@dataclass(frozen=True)
class Message:
    """One request from an agent. The agent signs it."""

    sender: str
    action: str
    body: dict
    message_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    sent_at: float = field(default_factory=time.time)

    def signed_by(self, agent_keys: KeyPair) -> str:
        return agent_keys.sign(asdict(self))


@dataclass(frozen=True)
class Decision:
    """What the hub decided and why. Every decision is kept in hub.log."""

    accepted: bool
    reason: str
    agent_id: str
    culprit: str | None = None
    job: int = 0  # 0 means it was not part of a job


@dataclass
class Post:
    """Something an agent chose to say. It never changes trust."""

    post_id: int
    author: str
    kind: str  # work, thought, praise or question
    text: str
    job: int
    reply_to: int | None
    to: str | None  # the agent that a question is for
    sent_at: float
    about_job: bool = False  # said right after work, not in free time
    likes: list[str] = field(default_factory=list)


@dataclass
class Work:
    """A finished quiz, and everything needed to check it again later."""

    work_id: int
    job: int
    worker: str
    requester: str
    subject: str
    notes: str
    quiz: list[dict]
    checkers: list[str]
    receipts: list[Receipt]
    used_by: list[str] = field(default_factory=list)
    status: str = "in use"  # in use, on hold or removed
