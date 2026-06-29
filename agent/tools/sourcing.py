"""
Lead sourcing — the front of the funnel.

Turn criteria (sector, location, size) into a list of target companies. A list of
*companies* is easy; verified, deliverable *contact emails* are the hard, paid part,
which is what a B2B data API provides. This module defines the interface and ships an
offline stub; a real provider (Apollo, People Data Labs, Crunchbase) plugs in here.
"""

from __future__ import annotations
import os
from typing import Protocol

from agent.schema import Lead


class SourcingProvider(Protocol):
    def find_companies(self, sector: str, location: str = "",
                       size: str = "", limit: int = 10) -> list[Lead]: ...


class StubSourcing:
    """Offline sample sourcing so the full pipeline runs without a paid data API."""
    _SAMPLE = {
        "fintech": ["Ramp", "Mercury", "Brex", "Wise", "Pleo"],
        "saas": ["Notion", "Linear", "Vercel", "Retool", "Airtable"],
        "logistics": ["Flexport", "Project44", "Shippo", "Convoy", "Loadsmart"],
    }

    def find_companies(self, sector, location="", size="", limit=10) -> list[Lead]:
        names = self._SAMPLE.get(sector.lower().strip(),
                                 [f"{sector.title()} Company {i}" for i in range(1, 6)])
        return [Lead(company=n, domain=f"{n.lower().replace(' ', '')}.com") for n in names[:limit]]


class ApolloSourcing:
    """
    Real provider hook. Filter by sector/location/size and return companies with
    verified contacts. Requires an Apollo API key and a paid plan.
    """
    def __init__(self):
        self.api_key = os.environ["APOLLO_API_KEY"]

    def find_companies(self, sector, location="", size="", limit=10) -> list[Lead]:
        # Integration point: call the Apollo people/organization search endpoint,
        # map results -> Lead(company, domain, contact_name, contact_email).
        raise NotImplementedError(
            "Apollo sourcing is the paid plug-in. Wire the Apollo search API here, "
            "or set APOLLO_API_KEY and implement the mapping. Stub sourcing works offline."
        )


def get_sourcing() -> SourcingProvider:
    if os.environ.get("APOLLO_API_KEY"):
        return ApolloSourcing()
    return StubSourcing()
