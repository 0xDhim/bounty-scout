# Bounty Scout

A personal agent that lives on a Fly Sprite and hunts free-entry bounties
so its owner never pays to play.

Every run it scores a watchlist of bounties/hackathons (prize, deadline
distance, entry fee — paid entries are skipped outright) and files the
ranked shortlist as a GitHub issue. The GitHub credential never enters
the Sprite: the agent calls the Sprites connector gateway, which attaches
the token outside the VM.

## Run

```sh
DRY_RUN=1 python3 scout.py          # print the shortlist
GATEWAY_URL=http://sprite.internal/v1/gateway/github/<connection_id> \
GITHUB_REPO=0xDhim/bounty-scout python3 scout.py   # file it as an issue
```

Built for Fly.io Hack-mas 2026. Uses the Sprites GitHub connector.
