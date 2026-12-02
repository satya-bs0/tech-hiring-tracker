from __future__ import annotations

from ..http import Client
from ..models import Company, Job
from ..text import html_to_text


def fetch_recruitee(client: Client, c: Company) -> list[Job]:
    data = client.get_json(f"https://{c.board}.recruitee.com/api/offers/")
    out: list[Job] = []
    for j in data.get("offers", []):
        loc = ", ".join(x for x in [j.get("city"), j.get("country")] if x)
        out.append(Job(
            job_id=str(j["id"]), company=c.name, category=c.category, ats="recruitee",
            title=(j.get("title") or "").strip(), department=j.get("department") or "",
            locations=[loc] if loc else [], is_remote=bool(j.get("remote")),
            employment_type=j.get("employment_type_code") or "", posted_at=j.get("published_at") or "",
            url=j.get("careers_url", ""),
            description_text=html_to_text((j.get("description") or "") + " " + (j.get("requirements") or "")),
        ))
    return out
