"""Plain-language insights for each monthly snapshot.

Every insight is computed from the month's jobs and summary, so it stays correct as the
numbers change. Output: data/YYYY-MM/insights.md (renders on GitHub) and the top few in the README.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from statistics import median
from typing import Any

MIN_TECH_FOR_COMPANY_RANK = 50  # ignore tiny boards when ranking companies by share
_FDE = re.compile(r"forward[- ]deployed", re.I)


def _pct(part: float, whole: float) -> float:
    return round(100 * part / whole, 1) if whole else 0.0


def _insight(title: str, detail: str, **numbers: Any) -> dict[str, Any]:
    return {"title": title, "detail": detail, "numbers": numbers}


def build_insights(jobs: list[dict], summary: dict[str, Any], changes: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    o = summary["overall"]
    ind, us = summary["india_vs_us"]["India"], summary["india_vs_us"]["United States"]
    tech = [j for j in jobs if j["is_tech"]]
    ai = [j for j in jobs if j["is_ai_ml"]]

    # 1. Fresher-friendly roles, India vs US
    if ind["tech_jobs"]:
        out.append(_insight(
            f"Only {ind['pct_fresher_friendly_tech']}% of India tech openings are fresher-friendly",
            f"{ind['fresher_friendly_tech']:,} of {ind['tech_jobs']:,} India tech roles are internships, new-grad "
            f"or 0-year roles. In the US it is {us['pct_fresher_friendly_tech']}%.",
            india=ind["pct_fresher_friendly_tech"], us=us["pct_fresher_friendly_tech"]))

    # 2. Experience asked for AI roles
    years = [j["min_years_experience"] for j in ai if j["min_years_experience"] is not None]
    if years:
        low = sum(y <= 1 for y in years)
        out.append(_insight(
            f"The typical AI/ML job asks for {median(years):g} years of experience",
            f"Median minimum years across {len(years):,} AI/ML postings that state a number. "
            f"Only {low:,} ({_pct(low, len(years))}%) ask for 0–1 years.",
            median_years=median(years), zero_to_one=low))

    # 3. Top AI skills beyond Python
    if ai:
        sk = Counter(s for j in ai for s in j["skills"])
        top = [(s, _pct(c, len(ai))) for s, c in sk.most_common(6)]
        if top:
            listed = ", ".join(f"{s} {p}%" for s, p in top)
            out.append(_insight(
                f"{top[0][0]} is in {top[0][1]}% of AI/ML job posts",
                f"Most-mentioned skills in AI/ML postings: {listed}.", skills=dict(top)))

    # 4. AI share of tech: AI labs vs Big Tech, India vs US
    cats = summary.get("by_category", {})
    if cats:
        ranked = sorted(((c, v) for c, v in cats.items() if v["tech_jobs"]), key=lambda kv: -kv[1]["pct_ai_of_tech"])
        hi, lo = ranked[0], ranked[-1]
        out.append(_insight(
            f"{hi[0]}: {hi[1]['pct_ai_of_tech']}% of tech roles are AI/ML, vs {lo[1]['pct_ai_of_tech']}% at {lo[0]}",
            f"Across all companies it is {o['pct_ai_of_tech']}%. India {ind['pct_ai_of_tech']}%, "
            f"US {us['pct_ai_of_tech']}% ({ind['ai_ml_jobs']:,} vs {us['ai_ml_jobs']:,} AI/ML roles).",
            by_category={c: v["pct_ai_of_tech"] for c, v in ranked}))

    # 5. Forward Deployed Engineer
    fde = [j for j in jobs if _FDE.search(j["title"])]
    if fde:
        by = Counter(j["company"] for j in fde).most_common(4)
        out.append(_insight(
            f"{len(fde):,} open “Forward Deployed” roles",
            "Top companies: " + ", ".join(f"{c} {n}" for c, n in by) + ".", count=len(fde)))

    # 6. Remote work by category
    if cats:
        r = sorted(cats.items(), key=lambda kv: -kv[1]["pct_remote"])
        out.append(_insight(
            f"{r[0][0]}: {r[0][1]['pct_remote']}% remote. {r[-1][0]}: {r[-1][1]['pct_remote']}%",
            f"Overall {o['pct_remote']}% of roles are remote; only {ind['pct_remote']}% of India roles are.",
            by_category={c: v["pct_remote"] for c, v in r}))

    # 7. Salary transparency
    out.append(_insight(
        f"Salary is published on {us['pct_salary_published']}% of US roles and {ind['pct_salary_published']}% of India roles",
        "US pay-transparency laws drive this. Indian postings almost never show pay.",
        us=us["pct_salary_published"], india=ind["pct_salary_published"]))

    # 8. Company most focused on AI (by share)
    per: dict[str, list[dict]] = {}
    for j in tech:
        per.setdefault(j["company"], []).append(j)
    shares = [(c, _pct(sum(x["is_ai_ml"] for x in js), len(js)), len(js))
              for c, js in per.items() if len(js) >= MIN_TECH_FOR_COMPANY_RANK]
    if shares:
        shares.sort(key=lambda t: -t[1])
        out.append(_insight(
            f"Most AI-focused hirer: {shares[0][0]} ({shares[0][1]}% of its tech roles are AI/ML)",
            f"Among companies with at least {MIN_TECH_FOR_COMPANY_RANK} open tech roles. Next: "
            + ", ".join(f"{c} {p}%" for c, p, _ in shares[1:4]) + ".",
            ranking={c: p for c, p, _ in shares[:10]}))

    # 9. Biggest hirers
    if summary.get("top_ai_hirers") and summary.get("top_india_tech_hirers"):
        a, i = summary["top_ai_hirers"][0], summary["top_india_tech_hirers"][0]
        title = (f"{a['name']} leads both AI/ML roles ({a['count']:,}) and India tech roles ({i['count']:,})"
                 if a["name"] == i["name"] else
                 f"{a['name']} has the most open AI/ML roles ({a['count']:,}); {i['name']} leads India tech ({i['count']:,})")
        out.append(_insight(
            title, "Raw counts favour very large employers. The AI-focus ranking above uses share instead.",
            top_ai=a, top_india_tech=i))

    # 10. Month over month
    if changes.get("previous_month"):
        g = changes["biggest_growth"][:1]
        aig = [r for r in changes["ai_ml_growth"] if r["delta"] > 0][:3]
        detail = (f"{changes['new_roles']:,} new and {changes['closed_roles']:,} closed roles since "
                  f"{changes['previous_month']}, including {changes['new_ai_ml_roles']:,} new AI/ML roles.")
        if g:
            detail += f" Biggest net growth: {g[0]['company']} ({g[0]['delta']:+,})."
        if aig:
            detail += " AI/ML growth: " + ", ".join(f"{r['company']} {r['delta']:+,}" for r in aig) + "."
        out.insert(0, _insight(f"Open roles {changes['net_change']:+,} vs {changes['previous_month']}", detail,
                               net=changes["net_change"]))
    return out


def render_markdown(insights: list[dict[str, Any]], summary: dict[str, Any]) -> str:
    cov = summary["coverage"]
    lines = [
        f"# Insights: {summary['month']}",
        "",
        f"Auto-generated from `jobs.csv` ({summary['overall']['jobs']:,} open roles at {cov['companies_ok']} "
        f"companies, collected {summary['snapshot_date']}).",
        "",
    ]
    for n, ins in enumerate(insights, 1):
        lines += [f"## {n}. {ins['title']}", "", ins["detail"], ""]
    lines += [
        "---",
        "",
        "**Read these with care.** Only companies with a public job API are covered, so many Indian IT services "
        "and product companies are missing, and campus hiring often happens off these portals. Labels come from "
        "keyword rules (see [METHODOLOGY.md](../../METHODOLOGY.md)). These are open postings, not hires.",
        "",
    ]
    return "\n".join(lines)


def write_insights(jobs: list[dict], summary: dict[str, Any], changes: dict[str, Any], out_dir: Path) -> list[dict]:
    insights = build_insights(jobs, summary, changes)
    (out_dir / "insights.md").write_text(render_markdown(insights, summary))
    return insights
