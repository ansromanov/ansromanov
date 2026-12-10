#!/usr/bin/env python3
"""Render README.md from templates/README.md.tpl using public GitHub data.

Public data only, so the workflow's built-in GITHUB_TOKEN is enough (no personal token).
"""
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "ansromanov")
ORGS = ["CursedWay-Audio"]
TOKEN = os.environ.get("GITHUB_TOKEN")


def api(path):
    req = urllib.request.Request(f"https://api.github.com/{path}", headers={"Accept": "application/vnd.github+json"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def ago(ts):
    days = (datetime.now(timezone.utc) - datetime.fromisoformat(ts.replace("Z", "+00:00"))).days
    if days < 1:
        return "today"
    for size, unit in ((365, "year"), (30, "month"), (7, "week"), (1, "day")):
        if days >= size:
            n = days // size
            return f"{n} {unit}{'s' if n > 1 else ''} ago"


def latest_release(repo):
    try:
        return api(f"repos/{repo['full_name']}/releases/latest")
    except urllib.error.HTTPError as e:
        if e.code == 404:  # repo has no releases
            return None
        raise


# shortcut: only the 30 most recently pushed repos per owner are scanned; raise per_page if releases go missing.
sources = [f"users/{USER}/repos?type=owner"] + [f"orgs/{o}/repos?type=public" for o in ORGS]
repos = sorted(
    (r for src in sources for r in api(f"{src}&sort=pushed&per_page=30")
     if not r["fork"] and not r["archived"] and r["name"] != USER),
    key=lambda r: r["pushed_at"], reverse=True,
)

contributions = [
    f"- [{r['full_name']}]({r['html_url']}) - {r['description'] or ''} ({ago(r['pushed_at'])})"
    for r in repos[:5]
]

released = [(r, rel) for r in repos if (rel := latest_release(r))]
released.sort(key=lambda pair: pair[1]["published_at"], reverse=True)
releases = [
    f"- [{r['name']}]({r['html_url']}) ([{rel['tag_name']}]({rel['html_url']}), {ago(rel['published_at'])}) - {r['description'] or ''}"
    for r, rel in released[:5]
]

with open("templates/README.md.tpl", encoding="utf-8") as f:
    out = f.read().replace("<!-- contributions -->", "\n".join(contributions)).replace("<!-- releases -->", "\n".join(releases))
with open("README.md", "w", encoding="utf-8", newline="\n") as f:
    f.write(out)
