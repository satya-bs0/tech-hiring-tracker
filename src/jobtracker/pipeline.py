"""fetch -> normalize -> classify -> write snapshot -> summary/changes -> charts -> README."""
from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from typing import Any

from .charts import build_charts
from .classify import classify_rules
from .classify import claude as llm
from .config import SUPPORTED_ATS, load_companies
from .fetchers import FETCHERS
from .insights import write_insights
from .http import Client, NotFound, RobotsDisallowed
from .models import Company, Job
from .normalize import normalize
from .readme import update_readme
from .storage import read_jobs, write_jobs, write_json
from .summarize import build_changes, build_summary

log = logging.getLogger("jobtracker")


def _fetch_one(client: Client, c: Company) -> tuple[Company, list[Job], dict[str, Any]]:
    t0 = time.monotonic()
    rec: dict[str, Any] = {"company": c.name, "category": c.category, "ats": c.ats, "board": c.board}
    try:
        jobs = FETCHERS[c.ats](client, c)
        rec.update(status="ok" if jobs else "empty", jobs=len(jobs))
    except NotFound:
        jobs = []
        rec.update(status="failed", jobs=0, error="board not found (404)")
    except RobotsDisallowed as e:
        jobs = []
        rec.update(status="failed", jobs=0, error=f"disallowed by robots.txt: {e}")
    except Exception as e:  # one broken company must never fail the run
        jobs = []
        rec.update(status="failed", jobs=0, error=f"{type(e).__name__}: {e}"[:300])
    avail = c.options.get("_available")
    if avail and avail > len(jobs):
        rec["note"] = f"truncated: fetched {len(jobs)} of {avail} listed (max_jobs cap / API limit)"
    if c.options.get("_notes"):
        rec["note"] = "; ".join(c.options["_notes"])
    rec["seconds"] = round(time.monotonic() - t0, 1)
    log.info("%-28s %-15s %-7s %5d jobs  %5.1fs %s", c.name, c.ats, rec["status"], rec["jobs"], rec["seconds"], rec.get("error", ""))
    return c, jobs, rec


def _previous_month_dir(data_dir: Path, month: str) -> Path | None:
    prev = sorted(p for p in data_dir.glob("20[0-9][0-9]-[0-1][0-9]") if p.is_dir() and p.name < month)
    return prev[-1] if prev else None


def run(root: Path, *, month: str | None = None, only: list[str] | None = None, workers: int = 8,
        desc_chars: int = 300, use_llm: bool = True, update_readme_flag: bool = True,
        companies_file: str = "companies.yaml") -> dict[str, Any]:
    snapshot_date = date.today().isoformat()
    month = month or snapshot_date[:7]
    data_dir = root / "data"
    out = data_dir / month
    companies = load_companies(root / companies_file)
    if only:
        wanted = {o.lower() for o in only}
        companies = [c for c in companies if c.name.lower() in wanted]
    active = [c for c in companies if c.enabled and c.ats in SUPPORTED_ATS]
    unsupported = [{"company": c.name, "category": c.category, "reason": c.notes or f"ats={c.ats}"}
                   for c in companies if c.ats not in SUPPORTED_ATS or not c.enabled]

    client = Client(min_interval=1.0)
    all_jobs: list[Job] = []
    records: list[dict[str, Any]] = []
    t0 = time.monotonic()
    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futures = [ex.submit(_fetch_one, client, c) for c in active]
            for f in as_completed(futures):
                _, jobs, rec = f.result()
                all_jobs.extend(jobs)
                records.append(rec)
    finally:
        client.close()

    # normalize + classify (full description is used for classification, then truncated on write)
    seen: set[tuple[str, str]] = set()
    jobs: list[Job] = []
    for j in all_jobs:
        k = (j.company, j.job_id)
        if k in seen:
            continue
        seen.add(k)
        jobs.append(classify_rules(normalize(j, snapshot_date)))
    llm_calls = llm.refine(jobs, data_dir / "cache" / "llm_classifications.json") if use_llm else 0
    jobs.sort(key=lambda j: (j.company.lower(), j.title.lower(), j.job_id))

    run_report = {
        "month": month, "snapshot_date": snapshot_date, "duration_seconds": round(time.monotonic() - t0, 1),
        "total_jobs": len(jobs), "llm_calls": llm_calls,
        "companies": sorted(records, key=lambda r: (r["status"] != "failed", r["company"].lower())),
        "unsupported": unsupported,
    }
    write_jobs(jobs, out, desc_chars)
    write_json(run_report, out / "run_report.json")
    job_dicts = [j.to_dict() for j in jobs]
    summary = build_summary(job_dicts, run_report, month)
    write_json(summary, out / "summary.json")
    prev_dir = _previous_month_dir(data_dir, month)
    changes = build_changes(job_dicts, read_jobs(prev_dir / "jobs.json") if prev_dir else [], prev_dir.name if prev_dir else None)
    write_json(changes, out / "changes.json")
    build_charts(summary, out / "charts")
    insights = write_insights(job_dicts, summary, changes, out)
    if update_readme_flag:
        update_readme(root / "README.md", summary, changes, run_report, insights)
    return run_report
