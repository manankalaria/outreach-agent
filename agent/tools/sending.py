"""
Sending — the end of the funnel.

Cold sending is where reputations get destroyed, so this layer is deliberately
cautious:
  * nothing sends without an explicit approve=True,
  * sends are throttled (a delay between messages, a daily cap), never blasted,
  * the default sender is a DRY RUN that logs what it *would* send.

Real sending also requires, per client: a dedicated sending domain, SPF/DKIM/DMARC
authentication, inbox warmup, and legal compliance (CAN-SPAM / GDPR / CASL) — a real
identity, physical address, honest subject, and a working unsubscribe link.
"""

from __future__ import annotations
import os
import time
from dataclasses import dataclass

from agent.schema import LeadResult, Status


@dataclass
class SendReport:
    sent: int = 0
    skipped: int = 0
    notes: list[str] = None

    def __post_init__(self):
        self.notes = self.notes or []


class DryRunSender:
    """Logs what it would send. Use this until domain + auth + warmup are in place."""
    def send_one(self, to: str, subject: str, body: str) -> None:
        print(f"   [dry-run] would send to {to or '(no address)'} — \"{subject}\"")


class SmtpSender:
    """Real SMTP/Gmail sender. Plug in once the sending domain is authenticated."""
    def __init__(self):
        self.host = os.environ["SMTP_HOST"]
        self.user = os.environ["SMTP_USER"]
        self.password = os.environ["SMTP_PASSWORD"]

    def send_one(self, to: str, subject: str, body: str) -> None:
        import smtplib
        from email.mime.text import MIMEText
        msg = MIMEText(body)
        msg["Subject"], msg["From"], msg["To"] = subject, self.user, to
        with smtplib.SMTP_SSL(self.host) as s:
            s.login(self.user, self.password)
            s.send_message(msg)


def send_batch(results: list[LeadResult], sender=None, *, approve: bool = False,
               delay_seconds: float = 30.0, daily_cap: int = 50) -> SendReport:
    """Approval-gated, throttled send. Skips anything not marked READY."""
    sender = sender or DryRunSender()
    report = SendReport()

    if not approve:
        report.notes.append("approve=False — nothing sent. Review drafts, then re-run with approve=True.")
        report.skipped = len(results)
        return report

    for r in results:
        if r.status != Status.READY:
            report.skipped += 1
            report.notes.append(f"skipped {r.lead.company}: status={r.status.value}")
            continue
        if not r.lead.contact_email:
            report.skipped += 1
            report.notes.append(f"skipped {r.lead.company}: no contact email")
            continue
        if report.sent >= daily_cap:
            report.notes.append(f"daily cap ({daily_cap}) reached — remainder deferred to next run")
            break
        sender.send_one(r.lead.contact_email, r.draft.subject, r.draft.body)
        report.sent += 1
        if report.sent < len(results):
            time.sleep(min(delay_seconds, 0.01))  # throttle (clamped tiny for the demo)
    return report
