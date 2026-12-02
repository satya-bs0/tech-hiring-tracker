from __future__ import annotations

from datetime import datetime, timezone

from ..http import Client
from ..models import Company, Job
from ..text import html_to_text


def _salary(r: dict | None) -> str:
    if not r:
        return ""
    lo, hi, cur = r.get("min"), r.get("max"), r.get("currency", "")
    if lo is None and hi is None:
        return ""
    return f"{cur} {lo or ''}-{hi or ''} {r.get('interval', '')}".strip()


def fetch_lever(client: Client, c: Company) -> list[Job]:
    host = c.options.get("host", "api.lever.co")
    data = client.get_json(f"https://{host}/v0/postings/{c.board}", params={"mode": "json"})
    out: list[Job] = []
    for j in data:
        cat = j.get("categories") or {}
        locs = cat.get("allLocations") or ([cat["location"]] if cat.get("location") else [])
        created = j.get("createdAt")
        posted = datetime.fromtimestamp(created / 1000, tz=timezone.utc).isoformat() if created else ""
        desc = j.get("descriptionPlain") or html_to_text(j.get("description"))
        for lst in j.get("lists") or []:
            desc += "\n" + (lst.get("text") or "") + "\n" + html_to_text(lst.get("content"))
        desc += "\n" + (j.get("additionalPlain") or "")
        out.append(Job(
            job_id=str(j["id"]), company=c.name, category=c.category, ats="lever",
            title=(j.get("text") or "").strip(), department=cat.get("department") or cat.get("team") or "",
            locations=locs, employment_type=cat.get("commitment") or "", posted_at=posted,
            url=j.get("hostedUrl", ""), salary=_salary(j.get("salaryRange")), description_text=desc.strip(),
        ))
        if j.get("workplaceType") == "remote":
            out[-1].is_remote = True
        if j.get("country") and not locs:
            out[-1].locations = [j["country"]]
    return out
