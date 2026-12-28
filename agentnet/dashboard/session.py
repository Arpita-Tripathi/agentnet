"""Runs one story at a time in the background, and describes it for the page."""

import threading
import time

from fastapi import HTTPException

from agentnet.ai import AIError
from agentnet.core.hub import Hub
from agentnet.core.models import Decision
from agentnet.examples import load_notes
from agentnet.jobs.recall import do_job
from agentnet.network import build_network
from agentnet.social import let_agents_talk
from agentnet.stories import ATTACKS
from agentnet.stories.recall_story import run_recall_story


class Session:
    """The network on screen, and the story that is running in it."""

    def __init__(self, ai, seconds_per_step: float) -> None:
        self.ai = ai
        self.seconds_per_step = seconds_per_step
        self.lock = threading.Lock()
        self.worker: threading.Thread | None = None
        self.error = ""
        self.writing = ""  # the agent that is deciding what to post
        self.start_new_network("quiz")

    def start_new_network(self, story: str) -> None:
        self.story = story
        self.report = None  # filled when an attack ends
        self.agents = {}
        self.hub = Hub(on_decision=self.slow_down)
        if story == "quiz":
            _, self.agents = build_network(self.ai, self.hub)

    def slow_down(self, decision: Decision) -> None:
        """Give people time to follow each step, and to press stop."""
        if threading.current_thread() is self.worker and self.hub.owners and decision.job:
            time.sleep(self.seconds_per_step)

    def is_running(self) -> bool:
        return self.worker is not None and self.worker.is_alive()

    def run(self, story: str, subject: str, notes: str | None = None) -> None:
        """Start a story. A quiz uses the sample notes, unless other notes are given.

        "talk" is free time: agents chat about anything, or stay quiet.
        """
        with self.lock:
            if self.is_running():
                raise HTTPException(409, "Something is already running. Wait or stop the network.")
            if self.hub.network_stopped:
                raise HTTPException(409, "The network is stopped. Start it again first.")
            same_network = story in ("quiz", "talk") and self.story == "quiz"
            if not same_network:
                self.start_new_network("quiz" if story == "talk" else story)
            self.error = ""
            self.worker = threading.Thread(
                target=self._work, args=(story, subject, notes), daemon=True
            )
            self.worker.start()

    def _work(self, story: str, subject: str, notes: str | None) -> None:
        try:
            if story == "quiz":
                researcher = self.agents["researcher"]
                do_job(self.hub, researcher, self.agents, notes or load_notes(subject), subject)
                let_agents_talk(self.hub, self.agents, self.now_writing, after_job=True)
            elif story == "talk":
                let_agents_talk(self.hub, self.agents, self.now_writing)
            elif story == "recall":
                run_recall_story(self.ai, self.hub)
            else:
                self.report = ATTACKS[story](self.ai, self.hub)
        except AIError as error:
            self.error = str(error)
        except Exception as error:  # show it on screen instead of failing silently
            self.error = f"The run stopped early: {error}"
        finally:
            self.writing = ""

    def now_writing(self, agent_id: str) -> None:
        self.writing = agent_id
        time.sleep(self.seconds_per_step)  # let people see who is writing

    def state(self) -> dict:
        """Everything the page shows."""
        hub = self.hub
        return {
            "ai": self.ai.name,
            "live": self.ai.name.startswith("live"),
            "story": self.story,
            "running": self.is_running(),
            "error": self.error,
            "attack": self._attack(),
            "network_stopped": hub.network_stopped,
            "jobs": hub.job,
            "writing": self.writing,
            "posts": [
                {
                    "id": post.post_id,
                    "author": post.author,
                    "kind": post.kind,
                    "text": post.text,
                    "job": post.job,
                    "reply_to": post.reply_to,
                    "to": post.to,
                    "likes": list(post.likes),
                    "at": post.sent_at,
                    "about_job": post.about_job,
                }
                for post in list(hub.posts)
            ],
            "choices": list(hub.choices),
            "receipts": [
                {
                    "job": r.job,
                    "by": r.requester,
                    "agent": r.worker,
                    "passed": r.passed,
                    "change": r.trust_change,
                }
                for r in list(hub.receipt_book.receipts)
            ],
            "agents": [self._agent(agent_id) for agent_id in list(hub.agents)],
            "works": [
                {
                    "id": work.work_id,
                    "job": work.job,
                    "by": work.worker,
                    "subject": work.subject,
                    "checkers": work.checkers,
                    "used_by": work.used_by,
                    "status": work.status,
                    "quiz": work.quiz,
                }
                for work in list(hub.library)
            ],
            "log": [
                {"agent": d.agent_id, "text": d.reason, "ok": d.accepted, "job": d.job}
                for d in list(hub.log)
            ],
        }

    def _attack(self) -> dict | None:
        """How the last attack ended. A run that a person stopped proves nothing."""
        if self.report is None or self.hub.network_stopped:
            return None
        bad_agent = self.report.bad_agent
        return {
            "agent": bad_agent,
            "tried": self.report.tried,
            "stopped": self.report.stopped,
            "before": self.report.trust_before,
            "after": self.hub.trust[bad_agent],
        }

    def _agent(self, agent_id: str) -> dict:
        hub, profile = self.hub, self.hub.agents[agent_id]
        reason = hub.stopped.get(agent_id) or hub.flagged.get(agent_id) or ""
        status = "stopped" if agent_id in hub.stopped else "on hold" if reason else "working"
        return {
            "id": agent_id,
            "name": profile.name or agent_id,
            "persona": profile.persona,
            "model": self.ai.model_for(profile.skills),
            "owner": profile.owner,
            "verified": profile.owner in hub.verified_owners,
            "skills": profile.skills,
            "permissions": profile.permissions,
            "trust": hub.trust.get(agent_id, 0),
            "status": status,
            "reason": reason,
            "notices": hub.notices.get(agent_id, []),
        }
