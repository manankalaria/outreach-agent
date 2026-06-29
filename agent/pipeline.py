"""
The lead-research -> draft pipeline.

For each lead: research the company on the web, then draft outreach grounded in
what was found. The safeguard from observation #1 lives here:

    if research finds no genuine, specific information, we DO NOT ask the LLM to
    write a personalized email (that's where fabricated "signals" come from).
    We return a clearly-labeled generic draft, flagged needs_review.

That single rule is what makes the agent safe to trust on a real list.
"""

from __future__ import annotations

from agent.core import Agent
from agent.llm import parse_json
from agent.schema import Lead, Research, Draft, LeadResult, Status

_PROMPT = '''You are a lead-research and outreach agent for a B2B seller.

The seller offers: "{offer}"
Target company: "{company}"

Below are real web search results about the company. Use ONLY these — never invent
facts, numbers, news, or names that are not present in them.

Search results:
{context}

Produce:
1. summary: 1-2 factual sentences on what they do.
2. signals: 2-3 specific, recent facts from the results a seller could reference.
3. hooks: 2-3 specific personalization angles (no generic flattery).
4. email: a cold email under 110 words — open with a researched hook, connect it to
   the seller's offer, end with one low-friction ask. No "I hope this finds you well".

Respond with ONLY a JSON object:
{{"summary":"...","signals":["..."],"hooks":["..."],
  "email":{{"subject":"...","body":"..."}}}}'''


def _generic_draft(lead: Lead, offer: str) -> Draft:
    """Deterministic, fact-free fallback. No LLM, so nothing can be fabricated."""
    return Draft(
        subject=f"A quick idea for {lead.company}",
        body=(f"Hi {lead.contact_name or 'there'},\n\n"
              f"I work with teams like {lead.company} to {offer.rstrip('.').lower()}. "
              "If reducing repetitive manual work is on your radar, I'd be glad to share a "
              "couple of concrete examples. Open to a short call?\n\nBest,\nManan"),
    )


def process_lead(agent: Agent, lead: Lead, offer: str) -> LeadResult:
    search = agent.tool("search")
    try:
        hits = search.search(f"{lead.company} company news product hiring", max_results=5)
    except Exception as e:
        return LeadResult(lead, Research(summary=f"search error: {e}"), Draft(), Status.ERROR)

    # ---- no-data safeguard ----
    if not hits:
        draft = _generic_draft(lead, offer)
        return LeadResult(
            lead,
            Research(summary="No specific public information found for this company.",
                     found=False, confidence="low"),
            draft, Status.NEEDS_REVIEW)

    context = "\n".join(f"- {h.get('title','')}: {h.get('snippet','')} ({h.get('url','')})" for h in hits)
    try:
        data = parse_json(agent.llm.complete(
            _PROMPT.format(offer=offer, company=lead.company, context=context)))
    except Exception as e:
        return LeadResult(lead, Research(summary=f"draft error: {e}", found=True), Draft(), Status.ERROR)

    research = Research(
        summary=data.get("summary", ""),
        signals=data.get("signals", []),
        hooks=data.get("hooks", []),
        sources=[h.get("url", "") for h in hits if h.get("url")],
        found=True,
        confidence="medium" if len(hits) < 3 else "high",
    )
    email = data.get("email", {})
    draft = Draft(subject=email.get("subject", ""), body=email.get("body", ""))
    return LeadResult(lead, research, draft, Status.READY)


def run_pipeline(agent: Agent, leads: list[Lead], offer: str) -> list[LeadResult]:
    out = []
    for lead in leads:
        result = process_lead(agent, lead, offer)
        flag = {"ready": "✓", "needs_review": "⚠", "error": "✗"}.get(result.status.value, "?")
        print(f"   {flag} {lead.company:<22} {result.status.value}")
        out.append(result)
    return out
