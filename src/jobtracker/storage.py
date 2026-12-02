from __future__ import annotations

import csv
import json
from pathlib import Path

from .models import Job

LIST_FIELDS = {"locations", "skills", "countries"}


def write_jobs(jobs: list[Job], out_dir: Path, desc_chars: int) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for j in jobs:
        d = j.to_dict()
        if desc_chars >= 0 and len(d["description_text"]) > desc_chars:
            d["description_text"] = d["description_text"][:desc_chars].rstrip() + " …"
        rows.append(d)
    (out_dir / "jobs.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
    with (out_dir / "jobs.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=Job.field_names())
        w.writeheader()
        for d in rows:
            w.writerow({k: ("; ".join(v) if k in LIST_FIELDS else v) for k, v in d.items()})


def read_jobs(path: Path) -> list[dict]:
    return json.loads(path.read_text()) if path.exists() else []


def write_json(obj: object, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2))
