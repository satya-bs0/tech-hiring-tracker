from __future__ import annotations

from ..http import Client
from ..models import Company, Job
from ..text import html_to_text


def fetch_ashby(client: Client, c: Company) -> list[Job]:
    data = client.get_json(
        f"https://api.ashbyhq.com/posting-api/job-board/{c.board}", params={"includeCompensation": "true"}
    )
    out: list[Job] = []
    for j in data.get("jobs", []):
        if j.get("isListed") is False:
            continue
        locs = [j.get("location") or ""]
        locs += [s.get("location", "") for s in j.get("secondaryLocations") or []]
        locs = list(dict.fromkeys(l for l in locs if l))
        comp = (j.get("compensation") or {}).get("compensationTierSummary") or ""
        job = Job(
            job_id=str(j["id"]), company=c.name, category=c.category, ats="ashby",
            title=(j.get("title") or "").strip(), department=j.get("department") or j.get("team") or "",
            locations=locs, employment_type=j.get("employmentType") or "", posted_at=j.get("publishedAt") or "",
            url=j.get("jobUrl", ""), salary=comp,
            description_text=j.get("descriptionPlain") or html_to_text(j.get("descriptionHtml")),
            is_remote=bool(j.get("isRemote")) or j.get("workplaceType") == "Remote",
        )
        country = ((j.get("address") or {}).get("postalAddress") or {}).get("addressCountry")
        if country:
            job.locations = list(dict.fromkeys([*job.locations, country])) if not job.locations else job.locations
            job.country = country  # normalize.py re-resolves from locations first
        out.append(job)
    return out
