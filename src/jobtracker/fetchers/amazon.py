from __future__ import annotations

from datetime import datetime

from ..countries import country_code_to_name
from ..http import Client
from ..models import Company, Job
from ..text import html_to_text

PAGE = 100  # amazon.jobs search.json caps any single query at 10,000 hits


def _parse_date(s: str) -> str:
    try:
        return datetime.strptime(s, "%B %d, %Y").date().isoformat()
    except (ValueError, TypeError):
        return ""


def fetch_amazon(client: Client, c: Company) -> list[Job]:
    """amazon.jobs/en/search.json (the site's own JSON; allowed by robots.txt).

    The API caps each query at 10k hits, so we query per `category[]` (options.categories).
    """
    cats = c.options.get("categories") or [None]
    seen: dict[str, Job] = {}
    for cat in cats:
        offset, hits = 0, None
        while hits is None or offset < min(hits, 10000):
            params: dict = {"result_limit": PAGE, "offset": offset, "sort": "recent"}
            if cat:
                params["category[]"] = cat
            data = client.get_json("https://www.amazon.jobs/en/search.json", params=params)
            hits = int(data.get("hits", 0))
            jobs = data.get("jobs") or []
            if not jobs:
                break
            for j in jobs:
                jid = str(j.get("id_icims") or j.get("id"))
                country = country_code_to_name(j.get("country_code", ""))
                loc = j.get("normalized_location") or j.get("location") or ""
                desc = "\n".join(html_to_text(j.get(k)) for k in ("description", "basic_qualifications", "preferred_qualifications"))
                seen[jid] = Job(
                    job_id=jid, company=c.name, category=c.category, ats="amazon",
                    title=(j.get("title") or "").strip(), department=j.get("job_category") or "",
                    locations=[f"{loc}, {country}" if country and country not in loc else loc] if loc else [],
                    employment_type=j.get("job_schedule_type") or "", posted_at=_parse_date(j.get("posted_date", "")),
                    url="https://www.amazon.jobs" + (j.get("job_path") or ""), description_text=desc.strip(),
                )
            offset += PAGE
        if hits and hits > 10000:
            c.options.setdefault("_notes", []).append(f"{cat}: {hits} hits, API returns max 10000")
    return list(seen.values())
