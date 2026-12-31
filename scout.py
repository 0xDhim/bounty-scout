#!/usr/bin/env python3
"""Bounty Scout — a personal agent that lives on a Fly Sprite.

Every run it checks a watchlist of free-entry bounties/hackathons, scores
them (prize, deadline distance, entry fee), and files the shortlist as a
GitHub issue through the Sprites GitHub connector gateway. The GitHub token
never enters the Sprite: calls go to the gateway URL, which attaches the
credential outside the VM.

House rule: never pay to play. Paid-entry listings are listed as skipped.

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


def score(item, now):
    if item["entry_fee_usd"] > 0:
        return None  # never pay to play
    deadline = datetime.fromisoformat(item["deadline_iso"])
    days = (deadline - now).total_seconds() / 86400
    if days < 0:
        return None
    prize_pts = min(item["prize_usd"] / 25, 60)          # $1500+ maxes prize
    urgency_pts = 40 if days <= 3 else 30 if days <= 7 else 15 if days <= 14 else 5
    return round(prize_pts + urgency_pts)


def shortlist(now=None):
    now = now or datetime.now(timezone.utc)
    ranked, skipped = [], []
    for item in WATCHLIST:
        s = score(item, now)
        (ranked if s is not None else skipped).append((s, item))
    ranked.sort(key=lambda x: -x[0])
    lines = [f"## Bounty Scout shortlist — {now.isoformat()}",
             "Free-entry only. House rule: never pay to play.", ""]
    for s, item in ranked:
        lines.append(f"- **{s}/100** [{item['name']}] ({item['url']}) — "
                     f"${item['prize_usd']}, deadline {item['deadline_iso']}")
    if skipped:
        lines += ["", "### Skipped paid-entry / expired traps"]
        lines += [f"- {i['name']} ({i['url']})" for _, i in skipped]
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
