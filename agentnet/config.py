"""Reads the AI settings from the .env file."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).parent.parent / ".env"
PROVIDERS = ("saved", "groq")


@dataclass(frozen=True)
class Config:
    provider: str
    api_key: str = field(repr=False)  # repr=False keeps the key out of printed output
    model: str


def load_config() -> Config:
    load_dotenv(ENV_FILE)
    config = Config(
        provider=os.getenv("AI_PROVIDER", "").strip().lower() or "saved",
        api_key=os.getenv("AI_API_KEY", "").strip(),
        model=os.getenv("AI_MODEL", "").strip(),
    )
    if config.provider not in PROVIDERS:
        raise ValueError(f"AI_PROVIDER must be one of: {', '.join(PROVIDERS)}")
    if config.provider != "saved" and not config.api_key:
        raise ValueError(f"AI_API_KEY is empty, but {config.provider} needs a key")
    return config
