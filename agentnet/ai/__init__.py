"""The AI used by the agents: saved replies, or live calls to Groq.

Both have the same four methods, so agents don't care which one they get.
"""

from agentnet.ai.error import AIError
from agentnet.ai.groq_ai import GroqAI
from agentnet.ai.saved import SavedAI
from agentnet.config import Config

__all__ = ["AIError", "GroqAI", "SavedAI", "make_ai"]


def make_ai(config: Config) -> SavedAI | GroqAI:
    if config.provider == "groq":
        return GroqAI(config.api_key, config.model)
    return SavedAI()
