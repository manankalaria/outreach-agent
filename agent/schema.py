"""Typed data structures passed between the agent's stages."""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum


class Status(str, Enum):
    READY = "ready"                # researched + personalized, safe to review and send
    NEEDS_REVIEW = "needs_review"  # thin/no data — generic draft, do NOT send blindly
    ERROR = "error"


@dataclass
class Lead:
    company: str
    domain: str = ""
    contact_name: str = ""
    contact_email: str = ""


@dataclass
class Research:
    summary: str = ""
    signals: list[str] = field(default_factory=list)
    hooks: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    found: bool = False            # did we find genuine, specific information?
    confidence: str = "low"        # low | medium | high


@dataclass
class Draft:
    subject: str = ""
    body: str = ""


@dataclass
class LeadResult:
    lead: Lead
    research: Research
    draft: Draft
    status: Status = Status.READY

    def to_row(self) -> dict:
        """Flatten to a single CSV row."""
        return {
            "company": self.lead.company,
            "domain": self.lead.domain,
            "contact_name": self.lead.contact_name,
            "contact_email": self.lead.contact_email,
            "status": self.status.value,
            "confidence": self.research.confidence,
            "summary": self.research.summary,
            "signals": " | ".join(self.research.signals),
            "hooks": " | ".join(self.research.hooks),
            "subject": self.draft.subject,
            "body": self.draft.body,
            "sources": " | ".join(self.research.sources),
        }
