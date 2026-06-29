"""
Web research tool.

Interface + a real provider (Tavily — built for agents, has a free tier) and an
offline stub. The stub returns empty results for companies it doesn't know, which
is how we exercise the no-data path in tests.
"""

from __future__ import annotations
import os
from typing import Protocol


class SearchTool(Protocol):
    def search(self, query: str, max_results: int = 5) -> list[dict]: ...


class TavilySearch:
    def __init__(self):
        from tavily import TavilyClient
        self.client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])

    def search(self, query: str, max_results: int = 5) -> list[dict]:
        r = self.client.search(query=query, max_results=max_results)
        return [{"title": x.get("title", ""), "url": x.get("url", ""),
                 "snippet": x.get("content", "")} for x in r.get("results", [])]


class StubSearch:
    """Offline. Knows a couple of companies; returns nothing for the rest (no-data case)."""
    _KB = {
        "ramp": [{"title": "Ramp raises Series D", "url": "https://example.com/ramp",
                  "snippet": "Ramp, the corporate card and spend management company, announced new finance automation features."}],
        "notion": [{"title": "Notion ships AI features", "url": "https://example.com/notion",
                    "snippet": "Notion launched new AI tools and is expanding its team."}],
    }

    def search(self, query: str, max_results: int = 5) -> list[dict]:
        for name, results in self._KB.items():
            if name in query.lower():
                return results[:max_results]
        return []   # unknown company -> triggers the no-data safeguard


def get_search() -> SearchTool:
    if os.environ.get("TAVILY_API_KEY"):
        return TavilySearch()
    return StubSearch()
