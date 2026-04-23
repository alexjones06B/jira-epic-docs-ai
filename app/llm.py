"""LLM client abstraction.

Keeps the rest of the codebase vendor-agnostic. The MVP ships an OpenAI-style
implementation; swap it for Anthropic / Azure OpenAI / local models by adding
a new subclass.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Protocol

from .config import LLMSettings

log = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


def load_prompt(name: str) -> str:
    path = PROMPTS_DIR / name
    return path.read_text(encoding="utf-8")


class LLM(Protocol):
    def complete(self, system: str, user: str) -> str: ...


class OpenAILLM:
    """Thin OpenAI Chat Completions wrapper.

    The `openai` SDK is imported lazily so the scaffold remains importable
    without the dependency installed.
    """

    def __init__(self, settings: LLMSettings) -> None:
        self._settings = settings

    def complete(self, system: str, user: str) -> str:
        from openai import OpenAI  # type: ignore import-not-found

        client = OpenAI(api_key=self._settings.api_key)
        resp = client.chat.completions.create(
            model=self._settings.model,
            temperature=self._settings.temperature,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return resp.choices[0].message.content or ""


def build_llm(settings: LLMSettings) -> LLM:
    provider = settings.provider.lower()
    if provider == "openai":
        return OpenAILLM(settings)
    raise NotImplementedError(f"LLM provider not yet supported: {settings.provider}")
