from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="jobtracker", description="Monthly tech & AI job snapshot from official career APIs.")
    p.add_argument("--root", default=os.getcwd(), help="repo root (contains companies.yaml)")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="fetch + classify + summary + charts + README")
    r.add_argument("--month", help="YYYY-MM folder name (default: current month)")
    r.add_argument("--only", nargs="*", help="limit to these company names")
    r.add_argument("--workers", type=int, default=8)
    r.add_argument("--desc-chars", type=int, default=300, help="truncate stored descriptions (-1 = keep full)")
    r.add_argument("--no-llm", action="store_true", help="skip Claude refinement even if ANTHROPIC_API_KEY is set")
    r.add_argument("--no-readme", action="store_true")
    r.add_argument("--companies", default="companies.yaml")

    d = sub.add_parser("detect", help="auto-detect / verify ATS boards for companies.yaml")
    d.add_argument("--only", nargs="*")

    s = sub.add_parser("report", help="rebuild summary/charts/insights/README from an existing snapshot")
    s.add_argument("month")

    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    root = Path(args.root).resolve()

    if args.cmd == "run":
        from .pipeline import run
        rep = run(root, month=args.month, only=args.only, workers=args.workers, desc_chars=args.desc_chars,
                  use_llm=not args.no_llm, update_readme_flag=not args.no_readme, companies_file=args.companies)
        failed = [c for c in rep["companies"] if c["status"] == "failed"]
        print(f"\n{rep['total_jobs']:,} jobs from {len(rep['companies']) - len(failed)} companies; "
              f"{len(failed)} failed; {len(rep['unsupported'])} unsupported. -> data/{rep['month']}/")
        return 0
    if args.cmd == "detect":
        from .detect import detect
        res = detect(root, args.only)
        (root / "data").mkdir(exist_ok=True)
        (root / "data" / "detect_report.json").write_text(json.dumps(res, indent=2))
        for row in res:
            print(f"{row['company']:28} {row['status']:28} {row.get('ats', ''):16} {row.get('board', ''):30} {row.get('jobs', '')}")
        return 0
    if args.cmd == "report":
        from .charts import build_charts
        from .readme import update_readme
        from .storage import read_jobs, write_json
        from .summarize import build_summary
        out = root / "data" / args.month
        jobs = read_jobs(out / "jobs.json")
        rep = json.loads((out / "run_report.json").read_text())
        summary = build_summary(jobs, rep, args.month)
        write_json(summary, out / "summary.json")
        build_charts(summary, out / "charts")
        changes = json.loads((out / "changes.json").read_text()) if (out / "changes.json").exists() else {}
        from .insights import write_insights
        insights = write_insights(jobs, summary, changes, out)
        update_readme(root / "README.md", summary, changes, rep, insights)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
