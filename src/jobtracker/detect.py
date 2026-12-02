"""Auto-detect / verify each company's ATS board.

For every company in companies.yaml, try the configured board first, then candidate slugs
(`candidates:` in YAML, else derived from the name) on Greenhouse, Lever, Ashby, SmartRecruiters,
Workable and Recruitee. Writes data/detect_report.json and prints a table.
"""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import yaml

from .http import Client, NotFound

PROBES = {
    "greenhouse": ("https://boards-api.greenhouse.io/v1/boards/{s}/jobs", lambda d: len(d.get("jobs", []))),
    "lever": ("https://api.lever.co/v0/postings/{s}?mode=json", lambda d: len(d) if isinstance(d, list) else 0),
    "ashby": ("https://api.ashbyhq.com/posting-api/job-board/{s}", lambda d: len(d.get("jobs", []))),
    "smartrecruiters": ("https://api.smartrecruiters.com/v1/companies/{s}/postings?limit=1", lambda d: int(d.get("totalFound", 0))),
    "workable": ("https://apply.workable.com/api/v1/widget/accounts/{s}", lambda d: len(d.get("jobs", []))),
    "recruitee": ("https://{s}.recruitee.com/api/offers/", lambda d: len(d.get("offers", []))),
}


def slug_candidates(name: str) -> list[str]:
    base = re.sub(r"[^a-z0-9 ]", "", name.lower())
    words = base.split()
    c = ["".join(words), "-".join(words), words[0] if words else base, "".join(words) + "ai",
         "".join(words) + "-ai", "".join(words) + "hq", "".join(words) + "careers"]
    return list(dict.fromkeys(x for x in c if x))


def probe(client: Client, ats: str, slug: str) -> int | None:
    url, count = PROBES[ats]
    try:
        return count(client.get_json(url.format(s=slug)))
    except NotFound:
        return None
    except Exception:
        return None


def detect(root: Path, only: list[str] | None = None) -> list[dict[str, Any]]:
    rows = yaml.safe_load((root / "companies.yaml").read_text())["companies"]
    if only:
        rows = [r for r in rows if r["name"].lower() in {o.lower() for o in only}]
    client = Client(min_interval=0.5, retries=1)

    def one(r: dict) -> dict[str, Any]:
        res: dict[str, Any] = {"company": r["name"], "configured": f"{r.get('ats')}:{r.get('board', '')}"}
        if r.get("ats") in PROBES and r.get("board"):
            n = probe(client, r["ats"], r["board"])
            if n:
                return {**res, "status": "verified", "ats": r["ats"], "board": r["board"], "jobs": n}
        if r.get("ats") in ("workday", "amazon"):
            return {**res, "status": "custom (verified at run time)", "ats": r["ats"], "board": r.get("board", "")}
        found = []
        for slug in r.get("candidates") or slug_candidates(r["name"]):
            for ats in PROBES:
                n = probe(client, ats, slug)
                if n:
                    found.append({"ats": ats, "board": slug, "jobs": n})
        if found:
            best = max(found, key=lambda f: f["jobs"])
            return {**res, "status": "detected", **best, "alternatives": found}
        return {**res, "status": "not found"}

    with ThreadPoolExecutor(6) as ex:
        out = list(ex.map(one, rows))
    client.close()
    return out
