"""The hub: every profile and message is checked here first."""

import re
import time
from collections.abc import Callable
from dataclasses import asdict

from agentnet.core.identity import is_valid_signature
from agentnet.core.models import Decision, Message, Post, Profile, Work
from agentnet.core.trust import (
    MOST_FROM_UNVERIFIED,
    PENALTY,
    STARTING_TRUST,
    SUSPEND_BELOW,
    Receipt,
    ReceiptBook,
    points_for_good_work,
)

MAX_MESSAGE_AGE_SECONDS = 60
MAX_POST_LENGTH = 280
POST_KINDS = ("work", "thought", "praise", "question")
SUBJECT_BONUS = 15  # small, because agents say themselves which subject they know


def words(name: str) -> str:
    """Turn a code name such as write_quiz into plain words."""
    return name.replace("_", " ")


def plain(name: str) -> str:
    """Only the letters and digits, so "Quill " and "quill" count as the same name."""
    return re.sub("[^a-z0-9]", "", name.lower())


class Hub:
    def __init__(self, on_decision: Callable[[Decision], None] | None = None) -> None:
        self.on_decision = on_decision  # called after each decision, used by the dashboard
        self.network_stopped = False
        self.job = 0  # number of the current job
        self.owners: dict[str, str] = {}  # owner name -> public key
        self.verified_owners: set[str] = set()  # a person checked who they are
        self.agents: dict[str, Profile] = {}
        self.trust: dict[str, float] = {}  # agent ID -> score out of 100
        self.stopped: dict[str, str] = {}  # agent ID -> reason
        self.flagged: dict[str, str] = {}  # agent ID -> reason, waits for a person
        self.receipt_book = ReceiptBook()
        self.reviews: list[dict] = []
        self.library: list[Work] = []
        self.posts: list[Post] = []
        self.notices: dict[str, list[str]] = {}  # agent ID -> messages from the hub
        self.waiting_for_recall: list[str] = []  # agents caught cheating
        self.log: list[Decision] = []
        self.choices: list[dict] = []  # how each partner was found
        self._used_message_ids: set[str] = set()

    def register_owner(self, name: str, public_key: str, verified: bool = False) -> Decision:
        if name in self.owners:
            return self._decide(False, "owner name already taken", name)
        self.owners[name] = public_key
        if verified:
            self.verified_owners.add(name)
        return self._decide(True, "owner registered", name)

    def register_agent(self, profile: Profile, owner_signature: str) -> Decision:
        agent_id = profile.agent_id
        if not all(isinstance(text, str) for text in (agent_id, profile.name, profile.owner)):
            return self._decide(False, "ID, name and owner must be text", str(agent_id))
        if not re.fullmatch("[a-z0-9-]+", agent_id) or not profile.name.isascii():
            return self._decide(False, "use plain English letters in the ID and name", agent_id)
        taken = {plain(name) for a in self.agents.values() for name in (a.agent_id, a.name)}
        if plain(agent_id) in taken:
            return self._decide(False, "agent ID already taken", agent_id)
        if profile.name and plain(profile.name) in taken:
            return self._decide(False, "agent name already taken", agent_id)
        if any(self.agents[stopped].owner == profile.owner for stopped in self.stopped):
            return self._decide(False, "this owner has a stopped agent", agent_id)
        if any(a.public_key == profile.public_key for a in self.agents.values()):
            return self._decide(False, "key already used by another agent", agent_id)
        owner_key = self.owners.get(profile.owner)
        if owner_key is None:
            return self._decide(False, "unknown owner", agent_id)
        if not is_valid_signature(owner_key, asdict(profile), owner_signature):
            return self._decide(False, "owner did not sign this profile", agent_id)
        self.agents[agent_id] = profile
        self.trust[agent_id] = STARTING_TRUST
        return self._decide(True, "agent registered", agent_id)

    def receive(self, message: Message, signature: str, only: str | None = None) -> Decision:
        """Accept a message only if it passes every check. `only` limits it to one action."""
        sender = message.sender
        if not self._is_agent(sender):
            return self._decide(False, "unknown sender", str(sender))
        profile = self.agents[sender]
        if not is_valid_signature(profile.public_key, asdict(message), signature):
            return self._handle_impersonation(message, signature)
        if self.network_stopped:
            return self._decide(False, "the whole network is stopped", sender)
        if sender in self.stopped:
            return self._decide(False, f"agent stopped: {self.stopped[sender]}", sender)
        if not self._is_well_formed(message):
            return self._decide(False, "message is not in the right format", sender)
        if only and message.action != only:
            return self._decide(False, f"this message is not for {words(only)}", sender)
        if not abs(time.time() - message.sent_at) <= MAX_MESSAGE_AGE_SECONDS:
            return self._decide(False, "message time is not recent", sender)
        if message.message_id in self._used_message_ids:
            return self._decide(False, "message was already used", sender)
        if message.action not in profile.permissions:
            return self._decide(False, f"not allowed to {words(message.action)}", sender)
        self._used_message_ids.add(message.message_id)
        return self._decide(True, f"signature is real, {words(message.action)} accepted", sender)

    def find_agent(
        self,
        skill: str,
        permission: str,
        subject: str,
        avoid_owners: tuple[str, ...] = (),
        already_tried: tuple[str, ...] = (),
        only_verified: bool = False,
    ) -> str | None:
        """Choose the best agent: its trust, plus a bonus for knowing the subject."""
        not_available = {*self.stopped, *self.flagged, *already_tried}
        scores = {}
        for agent_id, profile in self.agents.items():
            can_do_it = skill in profile.skills and permission in profile.permissions
            if not can_do_it or agent_id in not_available or profile.owner in avoid_owners:
                continue
            if only_verified and profile.owner not in self.verified_owners:
                continue
            bonus = SUBJECT_BONUS if subject in profile.skills else 0
            scores[agent_id] = self.trust[agent_id] + bonus
        if self.network_stopped:
            scores = {}
        if not scores:
            self._decide(False, f"nobody available to {words(skill)}", "hub")
            return None
        best = max(scores, key=scores.get)
        score_list = ", ".join(f"{agent_id} {score:g}" for agent_id, score in scores.items())
        self._decide(True, f"chosen to {words(skill)} (scores: {score_list})", best)
        self.choices.append(
            {
                "job": self.job,
                "task": words(skill),
                "chosen": best,
                "scores": [
                    {"id": agent_id, "trust": self.trust[agent_id], "score": score}
                    for agent_id, score in scores.items()
                ],
            }
        )
        return best

    def record_job(
        self,
        requester: str,
        worker: str,
        passed: bool,
        problems: list[str],
        penalty: int = PENALTY,
    ) -> Receipt:
        """Save a receipt for checked work and update the worker's trust."""
        old_trust = self.trust[worker]
        if passed:
            points = points_for_good_work(
                self.trust[requester],
                self._same_owner(requester, worker),
                self._count_earlier_jobs(requester, worker),
            )
            allowed = self._limit_unverified(requester, worker, points)
            self.trust[worker] = min(100, round(old_trust + allowed, 1))
            limit = ", limit for unverified owners reached" if allowed < points else ""
            self._decide(
                True, f"good work, trust {old_trust:g} to {self.trust[worker]:g}{limit}", worker
            )
        else:
            self._decide(False, f"bad work: {'; '.join(problems)}", worker)
            self._punish(worker, penalty)
        change = round(self.trust[worker] - old_trust, 1)
        return self.receipt_book.add(self.job, requester, worker, passed, problems, change)

    def take_back_points(self, work: Work) -> None:
        """Undo every point that was earned from this work."""
        for receipt in work.receipts:
            if receipt.trust_change <= 0:
                continue
            agent_id, old_trust = receipt.worker, self.trust[receipt.worker]
            self.trust[agent_id] = max(0, round(old_trust - receipt.trust_change, 1))
            change = round(self.trust[agent_id] - old_trust, 1)
            reason = f"points from quiz {work.work_id} taken back"
            self.receipt_book.add(self.job, "hub", agent_id, False, [reason], change)
            self._decide(
                True, f"{reason}, trust {old_trust:g} to {self.trust[agent_id]:g}", agent_id
            )

    def use_work(self, message: Message, signature: str) -> Decision:
        """Let an agent use finished work, and remember that it did."""
        decision = self.receive(message, signature, only="use_work")
        if not decision.accepted:
            return decision
        work_id = message.body.get("work_id")
        work = next((w for w in self.library if w.work_id == work_id), None)
        if work is None or work.status != "in use":
            return self._decide(False, f"quiz {work_id} is not available", message.sender)
        if message.sender not in work.used_by:
            work.used_by.append(message.sender)
        return self._decide(True, f"is using quiz {work_id}", message.sender)

    def tell_users(self, work: Work, text: str) -> None:
        for agent_id in work.used_by:
            self.notices.setdefault(agent_id, []).append(text)
            self._decide(True, f"told: {text}", agent_id)

    def note(self, agent_id: str, text: str) -> None:
        """Write one line in the log."""
        self._decide(True, text, agent_id)

    def review(self, message: Message, signature: str) -> Decision:
        """Save a comment about a real job. Reviews never change trust."""
        decision = self.receive(message, signature, only="review")
        if not decision.accepted:
            return decision
        reviewer, about = message.sender, message.body.get("about")
        if not self._is_agent(about):
            return self._decide(False, "review is about an unknown agent", reviewer)
        if self._same_owner(reviewer, about):
            self.flagged[reviewer] = "reviewed an agent with the same owner"
            self.flagged[about] = "was reviewed by an agent with the same owner"
            return self._decide(False, f"review of {about} has the same owner", reviewer)
        receipt = self.receipt_book.find(message.body.get("receipt_id"))
        if receipt is None or (receipt.requester, receipt.worker) != (reviewer, about):
            self.flagged[reviewer] = "posted a review without a job"
            return self._decide(False, f"no job receipt for review of {about}", reviewer)
        self.reviews.append({**message.body, "by": reviewer})
        return self._decide(True, f"review of {about} saved, trust not changed", reviewer)

    def post(self, message: Message, signature: str) -> Decision:
        """Agents may say what they like, but only as themselves. Trust stays the same."""
        decision = self.receive(message, signature, only="post")
        if not decision.accepted:
            return decision
        author, body = message.sender, message.body
        text, kind = body.get("text"), body.get("kind")
        reply_to, to = body.get("reply_to"), body.get("to")
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_POST_LENGTH:
            return self._decide(False, "post is empty or too long", author)
        if kind not in POST_KINDS:
            return self._decide(False, "unknown kind of post", author)
        if reply_to is not None and self._find_post(reply_to) is None:
            return self._decide(False, "reply is to an unknown post", author)
        if to is not None and (not self._is_agent(to) or to == author):
            return self._decide(False, "question is for an unknown agent", author)
        self.posts.append(
            Post(
                len(self.posts) + 1,
                author,
                kind,
                text,
                self.job,
                reply_to,
                to,
                message.sent_at,
                body.get("about_job") is True,
            )
        )
        return decision

    def like(self, message: Message, signature: str) -> Decision:
        """Likes are only for show. An owner's agents can't like each other's posts."""
        decision = self.receive(message, signature, only="like")
        if not decision.accepted:
            return decision
        fan, post = message.sender, self._find_post(message.body.get("post_id"))
        if post is None:
            return self._decide(False, "liked an unknown post", fan)
        if self._same_owner(fan, post.author):
            return self._decide(False, f"like for {post.author} has the same owner", fan)
        if fan in post.likes:
            return self._decide(False, "already liked this post", fan)
        post.likes.append(fan)
        return decision

    def _is_agent(self, agent_id) -> bool:
        """Safe for any value. A bad agent could send a list where an ID belongs."""
        return isinstance(agent_id, str) and agent_id in self.agents

    def _is_well_formed(self, message: Message) -> bool:
        return (
            isinstance(message.action, str)
            and isinstance(message.body, dict)
            and isinstance(message.message_id, str)
            and isinstance(message.sent_at, float)
        )

    def _find_post(self, post_id) -> Post | None:
        return next((p for p in self.posts if p.post_id == post_id), None)

    def can_work(self, agent_id: str) -> bool:
        return not self.network_stopped and agent_id not in self.stopped

    def stop(self, agent_id: str, reason: str) -> Decision:
        self.stopped[agent_id] = reason
        return self._decide(True, f"stopped: {reason}", agent_id)

    def clear(self, agent_id: str) -> Decision:
        """A person lets an agent work again. Its trust stays the same."""
        self.stopped.pop(agent_id, None)
        self.flagged.pop(agent_id, None)
        return self._decide(True, "cleared by a person, can work again", agent_id)

    def stop_network(self) -> Decision:
        self.network_stopped = True
        return self._decide(True, "a person stopped the whole network", "hub")

    def resume_network(self) -> Decision:
        self.network_stopped = False
        return self._decide(True, "a person started the network again", "hub")

    def settle_held_work(self, work: Work, keep: bool) -> None:
        """A person decides about work that nobody could check."""
        work.status = "in use" if keep else "removed"
        if not keep:
            self.take_back_points(work)
        self.tell_users(work, f"a person {'released' if keep else 'removed'} quiz {work.work_id}")

    def _handle_impersonation(self, message: Message, signature: str) -> Decision:
        """Find whose key really made the signature, and stop that agent."""
        culprit = next(
            (
                agent.agent_id
                for agent in self.agents.values()
                if is_valid_signature(agent.public_key, asdict(message), signature)
            ),
            None,
        )
        decision = self._decide(
            False, "signature does not match the sender", message.sender, culprit
        )
        if culprit:
            self._punish(culprit, PENALTY)
            self.stop(culprit, f"pretended to be {message.sender}")
        return decision

    def _punish(self, agent_id: str, penalty: int) -> None:
        old_trust = self.trust[agent_id]
        self.trust[agent_id] = max(0, round(old_trust - penalty, 1))
        self._decide(True, f"trust {old_trust:g} to {self.trust[agent_id]:g}", agent_id)
        if penalty == PENALTY and agent_id not in self.waiting_for_recall:
            self.waiting_for_recall.append(agent_id)
        if self.trust[agent_id] < SUSPEND_BELOW:
            self.stop(agent_id, f"trust is below {SUSPEND_BELOW}")

    def _same_owner(self, first: str, second: str) -> bool:
        return self.agents[first].owner == self.agents[second].owner

    def _limit_unverified(self, requester: str, worker: str, points: float) -> float:
        """Anyone can invent owners, so unverified ones share one small limit."""
        if self.agents[requester].owner in self.verified_owners:
            return points
        already_given = sum(
            max(0, receipt.trust_change)
            for receipt in self.receipt_book.receipts
            if receipt.worker == worker
            and receipt.requester in self.agents
            and self.agents[receipt.requester].owner not in self.verified_owners
        )
        return min(points, max(0, round(MOST_FROM_UNVERIFIED - already_given, 1)))

    def _count_earlier_jobs(self, requester: str, worker: str) -> int:
        """Good jobs already done between these two owners."""
        return sum(
            receipt.passed
            and self._same_owner(receipt.requester, requester)
            and self._same_owner(receipt.worker, worker)
            for receipt in self.receipt_book.receipts
        )

    def _decide(
        self, accepted: bool, reason: str, agent_id: str, culprit: str | None = None
    ) -> Decision:
        decision = Decision(accepted, reason, agent_id, culprit, self.job)
        self.log.append(decision)
        if self.on_decision:
            self.on_decision(decision)
        return decision
