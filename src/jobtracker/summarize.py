"""summary.json and changes.json from a list of job dicts."""
from __future__ import annotations

from collections import Counter, defaultdict
from statistics import median
from typing import Any

FOCUS_COUNTRIES = ["India", "United States"]
SENIORITY_ORDER = ["intern", "fresher", "junior", "mid", "senior", "staff+"]


def _pct(a: int, b: int) -> float:
    return round(100 * a / b, 1) if b else 0.0


def _slice(jobs: list[dict]) -> dict[str, Any]:
    tech = [j for j in jobs if j["is_tech"]]
    ai = [j for j in tech if j["is_ai_ml"]]
    ff = [j for j in tech if j["fresher_friendly"]]
    ai_ff = [j for j in ai if j["fresher_friendly"]]
    yrs = [j["min_years_experience"] for j in ai if j["min_years_experience"] is not None]
    return {
        "jobs": len(jobs), "tech_jobs": len(tech), "ai_ml_jobs": len(ai),
        "pct_tech_of_all": _pct(len(tech), len(jobs)), "pct_ai_of_tech": _pct(len(ai), len(tech)),
        "fresher_friendly_tech": len(ff), "pct_fresher_friendly_tech": _pct(len(ff), len(tech)),
        "fresher_friendly_ai": len(ai_ff), "pct_fresher_friendly_ai": _pct(len(ai_ff), len(ai)),
        "remote_jobs": sum(j["is_remote"] for j in jobs), "pct_remote": _pct(sum(j["is_remote"] for j in jobs), len(jobs)),
        "median_min_years_ai": median(yrs) if yrs else None,
        "pct_salary_published": _pct(sum(bool(j["salary"]) for j in jobs), len(jobs)),
    }


def _top(counter: Counter, n: int) -> list[dict[str, Any]]:
    return [{"name": k, "count": v} for k, v in counter.most_common(n)]


def build_summary(jobs: list[dict], run_report: dict, month: str) -> dict[str, Any]:
    tech = [j for j in jobs if j["is_tech"]]
    ai = [j for j in tech if j["is_ai_ml"]]
    by_company: dict[str, dict[str, Any]] = defaultdict(lambda: {"jobs": 0, "tech": 0, "ai_ml": 0, "india": 0, "india_tech": 0, "india_ai_ml": 0, "fresher_friendly_tech": 0})
    for j in jobs:
        b = by_company[j["company"]]
        b["category"] = j["category"]
        b["jobs"] += 1
        b["tech"] += j["is_tech"]
        b["ai_ml"] += j["is_ai_ml"]
        b["india"] += j["is_india"]
        b["india_tech"] += j["is_india"] and j["is_tech"]
        b["india_ai_ml"] += j["is_india"] and j["is_ai_ml"]
        b["fresher_friendly_tech"] += j["is_tech"] and j["fresher_friendly"]
    companies = sorted(({"company": k, **v} for k, v in by_company.items()), key=lambda r: -r["jobs"])
    by_category: dict[str, Any] = {}
    for cat in sorted({j["category"] for j in jobs}):
        by_category[cat] = _slice([j for j in jobs if j["category"] == cat])
    countries = Counter(c for j in jobs for c in (j.get("countries") or []) )
    return {
        "month": month,
        "snapshot_date": jobs[0]["snapshot_date"] if jobs else "",
        "overall": _slice(jobs),
        "coverage": {
            "companies_attempted": len(run_report.get("companies", [])),
            "companies_ok": sum(r["status"] == "ok" for r in run_report.get("companies", [])),
            "companies_empty": sum(r["status"] == "empty" for r in run_report.get("companies", [])),
            "companies_failed": sum(r["status"] == "failed" for r in run_report.get("companies", [])),
            "companies_unsupported": len(run_report.get("unsupported", [])),
        },
        "india_vs_us": {c: _slice([j for j in jobs if c in (j.get("countries") or [])]) for c in FOCUS_COUNTRIES},
        "india_remote_or_india": _slice([j for j in jobs if j["is_india"] or j["is_remote"]]),
        "by_category": by_category,
        "by_company": companies,
        "role_families_tech": _top(Counter(j["role_family"] for j in tech), 30),
        "role_families_all": _top(Counter(j["role_family"] for j in jobs), 30),
        "seniority_tech": {s: sum(j["seniority"] == s for j in tech) for s in SENIORITY_ORDER},
        "seniority_ai": {s: sum(j["seniority"] == s for j in ai) for s in SENIORITY_ORDER},
        "top_skills_tech": _top(Counter(s for j in tech for s in j["skills"]), 25),
        "top_skills_ai": _top(Counter(s for j in ai for s in j["skills"]), 25),
        "top_skills_india_ai": _top(Counter(s for j in ai if j["is_india"] for s in j["skills"]), 15),
        "top_ai_hirers": _top(Counter(j["company"] for j in ai), 15),
        "top_india_tech_hirers": _top(Counter(j["company"] for j in tech if j["is_india"]), 15),
        "top_india_ai_hirers": _top(Counter(j["company"] for j in ai if j["is_india"]), 15),
        "top_countries": _top(countries, 15),
    }


def build_changes(curr: list[dict], prev: list[dict], prev_month: str | None) -> dict[str, Any]:
    if not prev:
        return {"previous_month": None, "note": "first snapshot: no month-over-month comparison yet"}
    key = lambda j: (j["company"], j["job_id"])  # noqa: E731
    cur_k, prev_k = {key(j): j for j in curr}, {key(j): j for j in prev}
    new = [cur_k[k] for k in cur_k.keys() - prev_k.keys()]
    closed = [prev_k[k] for k in prev_k.keys() - cur_k.keys()]
    cur_c, prev_c = Counter(j["company"] for j in curr), Counter(j["company"] for j in prev)
    delta = {c: cur_c.get(c, 0) - prev_c.get(c, 0) for c in set(cur_c) | set(prev_c)}
    ai_now, ai_prev = Counter(j["company"] for j in curr if j["is_ai_ml"]), Counter(j["company"] for j in prev if j["is_ai_ml"])
    return {
        "previous_month": prev_month,
        "total_now": len(curr), "total_prev": len(prev), "net_change": len(curr) - len(prev),
        "new_roles": len(new), "closed_roles": len(closed),
        "new_ai_ml_roles": sum(j["is_ai_ml"] for j in new),
        "new_india_roles": sum(j["is_india"] for j in new),
        "biggest_growth": sorted(({"company": c, "delta": d} for c, d in delta.items() if d > 0), key=lambda r: -r["delta"])[:10],
        "biggest_decline": sorted(({"company": c, "delta": d} for c, d in delta.items() if d < 0), key=lambda r: r["delta"])[:10],
        "ai_ml_growth": sorted(({"company": c, "delta": ai_now.get(c, 0) - ai_prev.get(c, 0)} for c in set(ai_now) | set(ai_prev)), key=lambda r: -r["delta"])[:10],
        "sample_new_ai_titles": sorted({f'{j["company"]}: {j["title"]}' for j in new if j["is_ai_ml"]})[:25],
    }
