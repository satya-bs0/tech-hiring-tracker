from __future__ import annotations

from ..http import Client
from ..models import Company, Job
from ..text import html_to_text


def fetch_greenhouse(client: Client, c: Company) -> list[Job]:
    data = client.get_json(f"https://boards-api.greenhouse.io/v1/boards/{c.board}/jobs", params={"content": "true"})
    out: list[Job] = []
    for j in data.get("jobs", []):
        depts = [d.get("name", "") for d in j.get("departments") or []]
        locs = [(j.get("location") or {}).get("name", "")]
        locs += [o.get("location") or o.get("name", "") for o in j.get("offices") or []]
        locs = list(dict.fromkeys(l for l in locs if l))
        out.append(Job(
            job_id=str(j["id"]), company=c.name, category=c.category, ats="greenhouse",
            title=(j.get("title") or "").strip(), department=", ".join(d for d in depts if d),
            locations=locs, posted_at=j.get("first_published") or j.get("updated_at") or "",
            url=j.get("absolute_url", ""),
            description_text=html_to_text(j.get("content"), escaped=True),
        ))
    return out
