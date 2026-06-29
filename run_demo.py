"""
Outreach agent — command line.

The funnel, front to back:

    source   criteria (sector/location) -> target companies        (front of funnel)
    run      companies -> researched, drafted outreach              (the core agent)
    send     approved drafts -> throttled, dry-run sending          (end of funnel)

Everything runs offline with stubs. Add keys (.env) to switch on real providers:
    LLM_PROVIDER=anthropic|gemini, TAVILY_API_KEY, APOLLO_API_KEY, SMTP_*.
"""

from __future__ import annotations
import csv
import argparse

from dotenv import load_dotenv
load_dotenv()

from agent.core import Agent
from agent.schema import Lead, LeadResult, Research, Draft, Status
from agent.tools.search import get_search
from agent.tools.sourcing import get_sourcing
from agent.tools.sending import send_batch
from agent.pipeline import run_pipeline


def _read_leads(path: str) -> list[Lead]:
    with open(path, newline="", encoding="utf-8") as f:
        return [Lead(company=r.get("company", "").strip(), domain=r.get("domain", "").strip(),
                     contact_name=r.get("contact_name", "").strip(),
                     contact_email=r.get("contact_email", "").strip())
                for r in csv.DictReader(f) if r.get("company")]


def _write_rows(path: str, rows: list[dict]) -> None:
    if not rows:
        return
    # utf-8-sig writes a BOM so Excel on Windows reads dashes/accents correctly
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def cmd_source(args):
    leads = get_sourcing().find_companies(args.sector, args.location, args.size, args.limit)
    rows = [{"company": l.company, "domain": l.domain,
             "contact_name": l.contact_name, "contact_email": l.contact_email} for l in leads]
    _write_rows(args.out, rows)
    print(f"Sourced {len(leads)} companies in '{args.sector}' -> {args.out}")
    for l in leads:
        print(f"   • {l.company}")


def cmd_run(args):
    agent = Agent().register("search", get_search())
    leads = _read_leads(args.infile)
    print(f"Researching and drafting for {len(leads)} leads:")
    results = run_pipeline(agent, leads, args.offer)
    _write_rows(args.out, [r.to_row() for r in results])
    ready = sum(r.status == Status.READY for r in results)
    review = sum(r.status == Status.NEEDS_REVIEW for r in results)
    print(f"\n{ready} ready, {review} need review -> {args.out}")


def cmd_send(args):
    # rebuild LeadResults from the run output so send can be a separate, deliberate step
    results = []
    with open(args.infile, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            lead = Lead(row["company"], row.get("domain", ""), row.get("contact_name", ""),
                        row.get("contact_email", ""))
            results.append(LeadResult(
                lead,
                Research(summary=row.get("summary", ""), found=row.get("status") == "ready"),
                Draft(subject=row.get("subject", ""), body=row.get("body", "")),
                Status(row.get("status", "ready"))))
    print(f"Sending (approve={args.approve}, throttle={args.delay}s, cap={args.cap}):")
    report = send_batch(results, approve=args.approve, delay_seconds=args.delay, daily_cap=args.cap)
    print(f"\nsent={report.sent}  skipped={report.skipped}")
    for n in report.notes:
        print(f"   - {n}")


def main():
    ap = argparse.ArgumentParser(description="Lead-research & outreach agent")
    sub = ap.add_subparsers(required=True)

    s = sub.add_parser("source", help="find target companies from criteria")
    s.add_argument("--sector", required=True)
    s.add_argument("--location", default="")
    s.add_argument("--size", default="")
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--out", default="leads.csv")
    s.set_defaults(func=cmd_source)

    r = sub.add_parser("run", help="research + draft for a CSV of leads")
    r.add_argument("--in", dest="infile", default="leads.csv")
    r.add_argument("--offer", default="help small teams automate manual workflows with custom AI tools")
    r.add_argument("--out", default="leads_out.csv")
    r.set_defaults(func=cmd_run)

    se = sub.add_parser("send", help="throttled, approval-gated sending (dry-run by default)")
    se.add_argument("--in", dest="infile", default="leads_out.csv")
    se.add_argument("--approve", action="store_true")
    se.add_argument("--delay", type=float, default=30.0)
    se.add_argument("--cap", type=int, default=50)
    se.set_defaults(func=cmd_send)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
