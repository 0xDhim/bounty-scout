#!/usr/bin/env python3
"""Bounty Scout — a personal agent that lives on a Fly Sprite.

Every run it checks a watchlist of free-entry bounties/hackathons, scores
them (prize, deadline distance, entry fee), and files the shortlist as a
GitHub issue through the Sprites GitHub connector gateway. The GitHub token
never enters the Sprite: calls go to the gateway URL, which attaches the
credential outside the VM.

House rule: never pay to play. Paid-entry listings are listed as skipped,
with the reason kept separate from expired or malformed listings so the
shortlist never mislabels a listing as a paid trap when it is not.

Env:
  GATEWAY_URL   e.g. http://sprite.internal/v1/gateway/github/<connection_id>
                (Sprites 2) — set from the Sprites dashboard connector.
  GITHUB_REPO   owner/repo where the shortlist issue is filed.
  DRY_RUN=1     print the shortlist instead of filing an issue.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

# Watchlist: free-entry only. Add sources as {name, url, prize_usd,
# deadline_iso, entry_fee_usd}.
WATCHLIST = [
    {"name": "Fly.io Hack-mas 2026 — build a personal agent on a Sprite",
     "url": "https://fly.io/hackmas/", "prize_usd": 2500,
     "deadline_iso": "2027-01-02T08:00:00+00:00", "entry_fee_usd": 0},
    {"name": "TokenPocket Holiday Creator Challenge",
     "url": "https://superteam.fun/earn/listing/tokenpocket-holiday-creator-challenge",
     "prize_usd": 1000, "deadline_iso": "2027-01-04T15:59:00+00:00",
     "entry_fee_usd": 0},
]


def parse_deadline(value):
    """Parse an ISO deadline into an aware UTC datetime.

    Accepts a trailing ``Z`` and treats a naive timestamp as UTC, so a
    watchlist entry copied from a listing page cannot crash the run with a
    naive/aware comparison error. Raises ValueError on malformed input.
    """
    text = str(value).strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    deadline = datetime.fromisoformat(text)
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    return deadline.astimezone(timezone.utc)


def evaluate(item, now):
    """Return (score, None) for a ranked item or (None, reason) if skipped."""
    try:
        entry_fee = float(item.get("entry_fee_usd", 0) or 0)
        prize = float(item.get("prize_usd", 0) or 0)
    except (TypeError, ValueError):
        return None, "invalid prize/fee"
    if entry_fee > 0:
        return None, "paid entry"  # never pay to play
    try:
        deadline = parse_deadline(item["deadline_iso"])
    except (KeyError, TypeError, ValueError):
        return None, "invalid deadline"
    days = (deadline - now).total_seconds() / 86400
    if days < 0:
        return None, "expired"
    prize_pts = min(prize / 25, 60)          # $1500+ maxes prize
    urgency_pts = 40 if days <= 3 else 30 if days <= 7 else 15 if days <= 14 else 5
    return round(prize_pts + urgency_pts), None


def score(item, now):
    """Backwards-compatible score-only view of evaluate()."""
    return evaluate(item, now)[0]


def shortlist(now=None, watchlist=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    ranked, skipped = [], []
    for item in (WATCHLIST if watchlist is None else watchlist):
        s, reason = evaluate(item, now)
        if s is not None:
            ranked.append((s, item))
        else:
            skipped.append((reason, item))
    ranked.sort(key=lambda x: -x[0])
    lines = [f"## Bounty Scout shortlist — {now.isoformat()}",
             "Free-entry only. House rule: never pay to play.", ""]
    for s, item in ranked:
        lines.append(f"- **{s}/100** [{item['name']}] ({item['url']}) — "
                     f"${item['prize_usd']}, deadline {item['deadline_iso']}")
    if not ranked:
        lines.append("- No free-entry bounty is currently open on the watchlist.")
    if skipped:
        lines += ["", "### Skipped"]
        lines += [f"- {i['name']} ({i['url']}) — {reason}"
                  for reason, i in skipped]
    lines += ["", "_Filed by Bounty Scout, living on a Fly Sprite. "
              "No GitHub token on the Sprite — this went through the "
              "Sprites connector gateway._"]
    return "\n".join(lines)


def file_issue(body):
    gateway = os.environ["GATEWAY_URL"].rstrip("/")
    repo = os.environ["GITHUB_REPO"]
    req = urllib.request.Request(
        f"{gateway}/repos/{repo}/issues",
        data=json.dumps({"title": "Bounty Scout: daily free-bounty shortlist",
                         "body": body}).encode(),
        headers={"Content-Type": "application/json",
                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)["html_url"]


if __name__ == "__main__":
    body = shortlist()
    if os.environ.get("DRY_RUN") == "1" or "GATEWAY_URL" not in os.environ:
        print(body)
        sys.exit(0)
    print(file_issue(body))
