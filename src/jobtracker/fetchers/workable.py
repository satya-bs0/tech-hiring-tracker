from __future__ import annotations

from ..http import Client
from ..models import Company, Job
from ..text import html_to_text


def fetch_workable(client: Client, c: Company) -> list[Job]:
    data = client.get_json(f"https://apply.workable.com/api/v1/widget/accounts/{c.board}", params={"details": "true"})
    out: list[Job] = []
    for j in data.get("jobs", []):
        loc = ", ".join(x for x in [j.get("city"), j.get("state"), j.get("country")] if x)
        out.append(Job(
            job_id=str(j.get("shortcode") or j.get("id")), company=c.name, category=c.category, ats="workable",
            title=(j.get("title") or "").strip(), department=j.get("department") or "",
            locations=[loc] if loc else [], is_remote=bool(j.get("telecommuting")),
            employment_type=j.get("employment_type") or "", posted_at=j.get("published_on") or j.get("created_at") or "",
            url=j.get("url") or j.get("shortlink") or "", description_text=html_to_text(j.get("description")),
        ))
    return out
