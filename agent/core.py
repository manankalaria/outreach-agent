"""
The shared agent core.

An Agent is just an LLM plus a set of named tools. Capabilities are built as
pipelines that take an Agent and use its llm + tools. The lead-research pipeline is
the first capability; a future data-analysis agent would register its own tools
(e.g. a code-runner) and add a pipeline here — without touching this skeleton.
"""

from __future__ import annotations
from typing import Any

from agent.llm import get_llm, LLM


class Agent:
    def __init__(self, llm: LLM | None = None):
        self.llm: LLM = llm or get_llm()
        self.tools: dict[str, Any] = {}

    def register(self, name: str, tool: Any) -> "Agent":
        self.tools[name] = tool
        return self

    def tool(self, name: str) -> Any:
        if name not in self.tools:
            raise KeyError(f"tool '{name}' not registered on this agent")
        return self.tools[name]

    def has(self, name: str) -> bool:
        return name in self.tools
