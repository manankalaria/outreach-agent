"""
Pluggable LLM layer.

One interface, swappable providers, so the same pipeline runs on Claude, Gemini,
or an offline stub (used for tests and for running the demo without any keys).
Choose with LLM_PROVIDER = anthropic | gemini | stub.
"""

from __future__ import annotations
import os
import json
import re
from typing import Protocol


class LLM(Protocol):
    def complete(self, prompt: str, max_tokens: int = 1024) -> str: ...


class AnthropicLLM:
    def __init__(self, model="claude-sonnet-4-6"):
        import anthropic
        self.client = anthropic.Anthropic()
        self.model = model

    def complete(self, prompt: str, max_tokens: int = 1024) -> str:
        msg = self.client.messages.create(
            model=self.model, max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(b.text for b in msg.content if b.type == "text")


class GeminiLLM:
    def __init__(self, model="gemini-2.0-flash"):
        import google.generativeai as genai
        genai.configure(api_key=os.environ["GEMINI_API_KEY"])
        self.model = genai.GenerativeModel(model)

    def complete(self, prompt: str, max_tokens: int = 1024) -> str:
        resp = self.model.generate_content(
            prompt, generation_config={"max_output_tokens": max_tokens})
        return resp.text


class StubLLM:
    """Deterministic, offline. Returns valid JSON so the pipeline runs end-to-end in tests."""
    def complete(self, prompt: str, max_tokens: int = 1024) -> str:
        company = _extract(prompt, r'company:\s*"([^"]+)"') or "the company"
        return json.dumps({
            "summary": f"{company} is a company identified from the provided research notes.",
            "signals": [f"{company} recently shipped a product update",
                        f"{company} is hiring across several teams"],
            "hooks": [f"reference {company}'s recent product update",
                      f"tie the offer to {company}'s current hiring/growth"],
            "found": True,
            "confidence": "medium",
            "email": {
                "subject": f"A quick idea for {company}",
                "body": (f"Hi there,\n\nNoticed {company} shipped a recent update and is growing the team. "
                         "Teams at that stage usually start drowning in repetitive research and admin. "
                         "I build small AI tools that take that off your plate. Worth a 15-minute call to see if it fits?\n\nBest,\nManan"),
            },
        })


def get_llm() -> LLM:
    provider = os.environ.get("LLM_PROVIDER", "stub").lower()
    if provider == "anthropic":
        return AnthropicLLM()
    if provider == "gemini":
        return GeminiLLM()
    return StubLLM()


def parse_json(text: str) -> dict:
    """Pull the first JSON object out of an LLM response, tolerating prose or fences."""
    text = text.replace("```json", "").replace("```", "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("no JSON object in response")
    return json.loads(text[start:end + 1])


def _extract(text: str, pattern: str) -> str | None:
    m = re.search(pattern, text)
    return m.group(1) if m else None
