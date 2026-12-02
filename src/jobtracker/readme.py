"""Rewrite the block between <!-- STATS:START --> and <!-- STATS:END --> in README.md."""
from __future__ import annotations

from pathlib import Path
from typing import Any

START, END = "<!-- STATS:START -->", "<!-- STATS:END -->"


def render_stats(summary: dict[str, Any], changes: dict[str, Any], run_report: dict[str, Any],
                 insights: list[dict[str, Any]] | None = None) -> str:
    o, cov, m = summary["overall"], summary["coverage"], summary["month"]
    ind, us = summary["india_vs_us"]["India"], summary["india_vs_us"]["United States"]
    top_ai = ", ".join(f"{r['name']} ({r['count']})" for r in summary["top_ai_hirers"][:5])
    top_skills = ", ".join(r["name"] for r in summary["top_skills_ai"][:8])
    lines = [
        f"### Snapshot: {m} (collected {summary['snapshot_date']})",
        "",
        "| Metric | Value |", "|---|---|",
        f"| Open roles tracked | **{o['jobs']:,}** across {cov['companies_ok']} companies |",
        f"| Tech roles | {o['tech_jobs']:,} ({o['pct_tech_of_all']}% of all) |",
        f"| AI/ML roles | {o['ai_ml_jobs']:,} ({o['pct_ai_of_tech']}% of tech roles) |",
        f"| Fresher-friendly tech roles | {o['fresher_friendly_tech']:,} ({o['pct_fresher_friendly_tech']}%) |",
        f"| India roles | {ind['jobs']:,} ({ind['tech_jobs']:,} tech, {ind['ai_ml_jobs']:,} AI/ML) |",
        f"| US roles | {us['jobs']:,} ({us['tech_jobs']:,} tech, {us['ai_ml_jobs']:,} AI/ML) |",
        f"| Remote roles | {o['remote_jobs']:,} ({o['pct_remote']}%) |",
        f"| Top AI/ML hirers | {top_ai} |",
        f"| Most-asked AI/ML skills | {top_skills} |",
    ]
    if changes.get("previous_month"):
        lines.append(f"| Change vs {changes['previous_month']} | {changes['net_change']:+,} net "
                     f"({changes['new_roles']:,} new, {changes['closed_roles']:,} closed) |")
    if insights:
        lines += ["", f"**Top insights** ([all {len(insights)}](data/{m}/insights.md)):", ""]
        lines += [f"- **{i['title']}.** {i['detail']}" for i in insights[:3]]
    lines += [
        "",
        f"Coverage: {cov['companies_ok']} companies fetched OK, {cov['companies_empty']} empty, "
        f"{cov['companies_failed']} failed, {cov['companies_unsupported']} not supported. "
        f"Details: [`data/{m}/run_report.json`](data/{m}/run_report.json).",
        "",
        f'<p><img src="data/{m}/charts/top_ai_hirers_landscape.png" width="49%"> '
        f'<img src="data/{m}/charts/india_vs_us_landscape.png" width="49%"></p>',
        f'<p><img src="data/{m}/charts/top_skills_ai_landscape.png" width="49%"> '
        f'<img src="data/{m}/charts/seniority_landscape.png" width="49%"></p>',
        "",
        f"Files: [`jobs.csv`](data/{m}/jobs.csv) · [`jobs.json`](data/{m}/jobs.json) · "
        f"[`insights.md`](data/{m}/insights.md) · [`summary.json`](data/{m}/summary.json) · [`changes.json`](data/{m}/changes.json) · "
        f"[charts](data/{m}/charts/) (16:9 and 9:16)",
    ]
    return "\n".join(lines)


def update_readme(path: Path, summary: dict[str, Any], changes: dict[str, Any], run_report: dict[str, Any],
                  insights: list[dict[str, Any]] | None = None) -> bool:
    if not path.exists():
        return False
    text = path.read_text()
    if START not in text or END not in text:
        return False
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    path.write_text(f"{head}{START}\n{render_stats(summary, changes, run_report, insights)}\n{END}{tail}")
    return True
