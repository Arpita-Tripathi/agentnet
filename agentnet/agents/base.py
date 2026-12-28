"""What every agent can do: hold its keys, send signed messages, review and post."""

from agentnet.core.hub import Hub
from agentnet.core.identity import KeyPair
from agentnet.core.models import Decision, Message, Profile


class Agent:
    skills: tuple[str, ...] = ()
    permissions: tuple[str, ...] = ()

    def __init__(
        self, agent_id: str, owner: str, subject: str, ai, name: str = "", persona: str = ""
    ) -> None:
        self.keys = KeyPair()
        self.ai = ai
        self.profile = Profile(
            agent_id=agent_id,
            owner=owner,
            skills=self.skills + (subject,),
            permissions=self.permissions + ("review", "post", "like"),
            public_key=self.keys.public_key,
            name=name,
            persona=persona,
        )

    def send(self, hub: Hub, action: str, body: dict) -> Decision:
        """Sign a message and give it to the hub."""
        message = Message(self.profile.agent_id, action, body)
        return hub.receive(message, message.signed_by(self.keys))

    def review(self, hub: Hub, about: str, receipt_id: int | None, text: str) -> Decision:
        body = {"about": about, "receipt_id": receipt_id, "text": text}
        message = Message(self.profile.agent_id, "review", body)
        return hub.review(message, message.signed_by(self.keys))

    def think(self, sees: dict) -> dict:
        """Decide freely what to post, reply to or like, or stay quiet."""
        return self.ai.choose_post(sees)

    def post(
        self,
        hub: Hub,
        kind: str,
        text: str,
        reply_to: int | None = None,
        to: str | None = None,
        about_job: bool = False,
    ) -> Decision:
        body = {"kind": kind, "text": text, "reply_to": reply_to, "to": to, "about_job": about_job}
        message = Message(self.profile.agent_id, "post", body)
        return hub.post(message, message.signed_by(self.keys))

    def like(self, hub: Hub, post_id: int) -> Decision:
        message = Message(self.profile.agent_id, "like", {"post_id": post_id})
        return hub.like(message, message.signed_by(self.keys))
