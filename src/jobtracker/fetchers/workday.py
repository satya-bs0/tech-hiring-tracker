from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any

from ..http import Client
from ..models import Company, Job
from ..text import html_to_text

PAGE = 20  # Workday's list endpoint rejects larger pages
QUERY_CAP = 2000  # Workday stops paging a single query at ~2000 results
COUNTRY_FACETS = ("locationCountry", "locationHierarchy1", "Location_Country")


def _posted(s: str) -> str:
    s = (s or "").lower()
    if "today" in s:
        return date.today().isoformat()
    if "yesterday" in s:
        return (date.today() - timedelta(days=1)).isoformat()
    m = re.search(r"(\d+)\+?\s*days", s)
    if m and "+" not in s:
        return (date.today() - timedelta(days=int(m.group(1)))).isoformat()
    return ""  # "Posted 30+ Days Ago": exact date unknown


def _country_facet(facets: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]] | None:
    """Find the country facet (sometimes nested under 'locationMainGroup')."""
    stack = list(facets)
    while stack:
        f = stack.pop(0)
        vals = f.get("values") or []
        if f.get("facetParameter") in COUNTRY_FACETS and vals and "id" in vals[0]:
            return f["facetParameter"], vals
        stack.extend(v for v in vals if isinstance(v, dict) and "values" in v)
    return None


def fetch_workday(client: Client, c: Company) -> list[Job]:
    """board = 'tenant|host|site', e.g. 'nvidia|nvidia.wd5.myworkdayjobs.com|NVIDIAExternalCareerSite'.

    Workday's list view only says "3 Locations" and stops at ~2000 results per query, so when the site
    exposes a country facet we page through it one country at a time: that gives every job a country
    and gets past the 2000 cap. The list has no descriptions, so tech-looking roles get one detail
    request each (options.descriptions: "tech" default, true for all, false for none). max_jobs default 5000.
    """
    tenant, host, site = c.board.split("|")
    base = f"https://{host}/wday/cxs/{tenant}/{site}"
    max_jobs = int(c.options.get("max_jobs", 5000))
    # descriptions: "tech" (default) = detail call only for tech-looking titles; true = all; false = none
    desc_mode = c.options.get("descriptions", "tech")
    jobs: dict[str, Job] = {}
    paths: dict[str, str] = {}

    def page_through(facets: dict[str, list[str]], country: str | None) -> int:
        offset, total = 0, None
        while offset < min(total if total is not None else PAGE, QUERY_CAP) and len(jobs) < max_jobs:
            data = client.post_json(f"{base}/jobs", {"limit": PAGE, "offset": offset, "searchText": "", "appliedFacets": facets})
            if total is None:
                total = int(data.get("total", 0))
            postings = data.get("jobPostings") or []
            if not postings:
                break
            for p in postings:
                path = p.get("externalPath", "")
                bullets = p.get("bulletFields") or []
                jid = str(bullets[0] if bullets else path.rsplit("_", 1)[-1])
                loc_text = p.get("locationsText", "")
                if jid in jobs:
                    if country and country not in jobs[jid].locations:
                        jobs[jid].locations.append(country)
                    continue
                locs = [loc_text] if loc_text and not re.match(r"^\d+ Locations?$", loc_text) else []
                if country:
                    locs = [f"{loc_text}, {country}"] if locs and country.lower() not in loc_text.lower() else (locs or [country])
                jobs[jid] = Job(
                    job_id=jid, company=c.name, category=c.category, ats="workday",
                    title=(p.get("title") or "").strip(), locations=locs,
                    posted_at=_posted(p.get("postedOn", "")), url=f"https://{host}/{site}{path}",
                )
                paths[jid] = path
            offset += PAGE
        return total or 0

    first = client.post_json(f"{base}/jobs", {"limit": 1, "offset": 0, "searchText": "", "appliedFacets": {}})
    available = int(first.get("total", 0))
    facet = _country_facet(first.get("facets") or [])
    if facet:
        param, values = facet
        for v in sorted(values, key=lambda v: -int(v.get("count", 0))):
            if len(jobs) >= max_jobs:
                break
            page_through({param: [v["id"]]}, v.get("descriptor"))
        available = max(available, sum(int(v.get("count", 0)) for v in values))
    else:
        page_through({}, None)
    c.options["_available"] = available
    if desc_mode:
        _add_descriptions(client, base, jobs, paths, only_tech=(desc_mode == "tech"))
    return list(jobs.values())


def _looks_tech(title: str) -> bool:
    from ..classify.rules import TECH_FAMILIES, ai_signal, role_family

    return role_family(title) in TECH_FAMILIES or ai_signal(title, "")[0]


def _add_descriptions(client: Client, base: str, jobs: dict[str, Job], paths: dict[str, str], only_tech: bool) -> None:
    """One extra request per job (rate-limited per host): description, exact posting date, country."""
    for jid, job in jobs.items():
        # tech roles need the description; location-less roles need the country
        if only_tech and not _looks_tech(job.title) and job.locations:
            continue
        try:
            info = client.get_json(f"{base}{paths[jid]}").get("jobPostingInfo", {})
        except Exception:  # one bad detail page must not drop the job
            continue
        job.description_text = html_to_text(info.get("jobDescription"))
        job.employment_type = info.get("timeType", "") or job.employment_type
        job.posted_at = info.get("startDate") or job.posted_at
        country = (info.get("country") or {}).get("descriptor", "")
        if country and not any(country.lower() in l.lower() for l in job.locations):
            job.locations.append(country)
