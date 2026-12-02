from __future__ import annotations

from ..http import Client
from ..models import Company, Job


def fetch_smartrecruiters(client: Client, c: Company) -> list[Job]:
    """List endpoint only (no per-job detail calls): classification uses title/department/location."""
    out: list[Job] = []
    offset, total = 0, None
    while total is None or offset < total:
        data = client.get_json(f"https://api.smartrecruiters.com/v1/companies/{c.board}/postings",
                               params={"limit": 100, "offset": offset})
        total = int(data.get("totalFound", 0))
        items = data.get("content") or []
        if not items:
            break
        for j in items:
            loc = j.get("location") or {}
            loc_s = ", ".join(x for x in [loc.get("city"), loc.get("region"), (loc.get("country") or "").upper()] if x)
            out.append(Job(
                job_id=str(j["id"]), company=c.name, category=c.category, ats="smartrecruiters",
                title=(j.get("name") or "").strip(), department=(j.get("department") or {}).get("label", ""),
                locations=[loc_s] if loc_s else [], is_remote=bool(loc.get("remote")),
                employment_type=(j.get("typeOfEmployment") or {}).get("label", ""),
                posted_at=j.get("releasedDate", ""),
                url=f"https://jobs.smartrecruiters.com/{c.board}/{j['id']}",
                description_text=(j.get("experienceLevel") or {}).get("label", ""),
            ))
        offset += 100
    return out
