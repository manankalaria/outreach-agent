# Outreach Agent

## Screenshots
<img width="1052" height="647" alt="SS 2" src="https://github.com/user-attachments/assets/61966c1f-de06-43f0-bfcb-87d6c49ea390" />
<img width="576" height="100" alt="SS 1" src="https://github.com/user-attachments/assets/7ba3de08-2700-41e1-82d5-9fe46ac1ef58" />


**An autonomous lead-research and outreach agent. Give it target criteria or a list of companies; it researches each one on the web, drafts outreach grounded in what it actually found, and — once you approve — sends on a safe, throttled schedule.** It refuses to invent details about a company it can't find, which is what makes it safe to point at a real list.

This is the core of a full outbound pipeline, built so the two ends — lead sourcing and sending — plug in as modules.

```
  criteria (sector, location)         CSV of leads
            │                              │
            ▼                              ▼
      [ source ] ──────► companies ──► [ research + draft ] ──► drafts ──► [ send ]
       front of funnel                   the core agent              approval-gated,
                                                                     throttled, dry-run
```

---

## What it does

- **Researches each company live** and pulls out specific, recent signals (news, launches, hiring) — not generic flattery
- **Drafts outreach grounded in the research**, with the findings shown alongside so you can see *why* each email says what it says
- **Refuses to fabricate.** If it can't find genuine information, it does not ask the model to personalize — it returns a clearly-labeled generic draft flagged `needs_review`
- **Sends safely.** Nothing goes out without explicit approval; sends are throttled with a daily cap, never blasted
- **Modular by design** — sourcing, research, and sending are swappable tools on a shared agent core

---

## The no-data safeguard (why this is safe to trust)

The most damaging thing an outreach tool can do is invent a "signal" — one made-up detail and the sender looks like a fraud. So the pipeline enforces a hard rule: **the personalizing model only ever sees real search results, and if there are none, it is never called.** A company with no findings gets a deterministic, fact-free generic draft and a `needs_review` flag instead of a confident fake. You saw this in testing: the unknown company came back with an empty signals field and `needs_review`, while the known ones came back `ready`.

---

## Quickstart (offline, no keys)

```bash
pip install -r requirements.txt

# 1. source target companies from criteria
python run_demo.py source --sector fintech --limit 5 --out leads.csv

# 2. research + draft for each lead
python run_demo.py run --in sample_leads.csv --offer "build AI tools that automate outreach" --out leads_out.csv

# 3. review leads_out.csv, then send (dry-run, throttled, approval-gated)
python run_demo.py send --in leads_out.csv --approve
```

Out of the box it runs on offline stubs — sample sourcing, a small built-in search index, and a dry-run sender — so the whole funnel works with zero setup or cost.

---

## Switching on real providers

Copy `.env.example` to `.env` and fill in what you need; each is independent.

| Capability | Env | Provider |
|---|---|---|
| Answers / drafting | `LLM_PROVIDER=anthropic\|gemini` + key | Claude or Gemini |
| Web research | `TAVILY_API_KEY` | Tavily (free tier) |
| Lead sourcing | `APOLLO_API_KEY` | Apollo / B2B data API |
| Sending | `SMTP_*` | your authenticated sending domain |

---

## The modular core

An `Agent` is an LLM plus named tools; capabilities are pipelines that use them. The lead-research pipeline is the first capability. A future **data-analysis agent** registers its own tool (a code-runner) and adds a pipeline — the skeleton in `agent/core.py` doesn't change. That's how this repo grows without rewrites.

```
agent/
  core.py        the Agent skeleton (extension point)
  llm.py         pluggable LLM (Claude / Gemini / stub)
  pipeline.py    research -> draft, with the no-data safeguard
  schema.py      Lead, Research, Draft, LeadResult
  tools/
    search.py    web research      (Tavily / stub)
    sourcing.py  lead sourcing     (Apollo / stub)   ← front of funnel
    sending.py   throttled sending (SMTP / dry-run)  ← end of funnel
```

---

## Honest scope & roadmap

The research-and-draft core is complete and tested. The two ends are built as real interfaces with working offline stubs, and become production-ready by plugging in paid services:

- **Sourcing** returns a company list today; verified, deliverable contact emails need a B2B data API (Apollo, People Data Labs).
- **Sending** dry-runs today; live cold email also requires a dedicated sending domain, SPF/DKIM/DMARC authentication, inbox warmup, and legal compliance (CAN-SPAM / GDPR / CASL — real identity, physical address, working unsubscribe).

Drafts are a starting point: review before sending.

---

Built by **Manan Kalaria** — AI consultant and agent developer with a finance and strategy background. I build AI agents, RAG systems, and automation for teams.

- [github.com/manankalaria](https://github.com/manankalaria)
