#!/usr/bin/env python3
"""Render a compact SVG from GitHub's unauthenticated public events feed."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

USERNAME = "BhavarthPatel"
EVENTS_URL = f"https://api.github.com/users/{USERNAME}/events?per_page=100"
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "activity.svg"

EVENT_LABELS = {
    "PushEvent": "pushed updates to",
    "CreateEvent": "created something in",
    "PullRequestEvent": "updated a pull request in",
    "IssuesEvent": "worked on an issue in",
    "IssueCommentEvent": "joined a discussion in",
    "ReleaseEvent": "published a release in",
    "ForkEvent": "forked",
    "PublicEvent": "made public",
}


def fetch_events():
    request = Request(
        EVENTS_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "BhavarthProfileReadmeActivity/1.0",
        },
    )
    try:
        with urlopen(request, timeout=20) as response:
            if response.status != 200:
                raise RuntimeError(f"GitHub events API returned HTTP {response.status}")
            events = json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"GitHub events API returned HTTP {error.code}") from error
    except URLError as error:
        raise RuntimeError(f"Could not reach the GitHub events API: {error.reason}") from error

    if not isinstance(events, list):
        raise RuntimeError("GitHub events API returned an unexpected response")
    return events


def recent_public_events(events):
    rows = []
    for event in events:
        event_type = event.get("type")
        repository = event.get("repo", {}).get("name")
        created_at = event.get("created_at")
        label = EVENT_LABELS.get(event_type)
        if not label or not repository or not created_at:
            continue

        created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        rows.append((created, repository, label))
        if len(rows) == 5:
            break
    return rows


def render_svg(events):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    height = 94 + max(1, len(events)) * 38
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {height}" role="img" aria-labelledby="title description">',
        "<title id=\"title\">Recent public GitHub activity</title>",
        "<desc id=\"description\">A small feed generated from Bhavarth Patel's unauthenticated public GitHub events.</desc>",
        '<rect width="960" height="100%" rx="14" fill="#0b1020"/>',
        '<rect x="1" y="1" width="958" height="100%" rx="13" fill="none" stroke="#243754" stroke-width="2"/>',
        '<circle cx="28" cy="31" r="5" fill="#35c4e8"/>',
        '<text x="44" y="36" fill="#8ea7c3" font-family="Consolas, monospace" font-size="13" letter-spacing="1.5">LIVE SIGNAL / PUBLIC EVENTS</text>',
        f'<text x="936" y="36" text-anchor="end" fill="#607895" font-family="Consolas, monospace" font-size="11">REFRESHED {escape(now)}</text>',
        '<path d="M24 52H936" stroke="#1b2b43" stroke-width="1"/>',
    ]

    if not events:
        lines.extend(
            [
                '<text x="32" y="91" fill="#d9e8f7" font-family="Consolas, monospace" font-size="16">No recent public events in the GitHub feed.</text>',
                '<text x="32" y="116" fill="#7188a5" font-family="Consolas, monospace" font-size="12">Only public events are queried; private activity is never included.</text>',
            ]
        )
    else:
        for index, (created, repository, label) in enumerate(events):
            y = 81 + index * 38
            date = escape(created.strftime("%b %d"))
            repo = escape(repository[:48] + ("…" if len(repository) > 48 else ""))
            lines.extend(
                [
                    f'<text x="32" y="{y}" fill="#7892b1" font-family="Consolas, monospace" font-size="13">{date}</text>',
                    f'<text x="112" y="{y}" fill="#35c4e8" font-family="Consolas, monospace" font-size="14">{repo}</text>',
                    f'<text x="518" y="{y}" fill="#c6d5e6" font-family="Consolas, monospace" font-size="13">{escape(label)}</text>',
                    f'<circle cx="500" cy="{y - 4}" r="2" fill="#a78bfa"/>',
                ]
            )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main():
    events = recent_public_events(fetch_events())
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary_output = OUTPUT.with_suffix(".svg.tmp")
    temporary_output.write_text(render_svg(events), encoding="utf-8")
    temporary_output.replace(OUTPUT)
    print(f"Updated {OUTPUT.relative_to(Path(__file__).resolve().parents[1])} with {len(events)} public event(s).")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, TypeError) as error:
        print(f"Activity card update failed: {error}", file=sys.stderr)
        sys.exit(1)
