from __future__ import annotations

from pathlib import Path

import yaml

from .models import Company

SUPPORTED_ATS = {"greenhouse", "lever", "ashby", "workday", "smartrecruiters", "workable", "recruitee", "amazon"}


def load_companies(path: Path) -> list[Company]:
    raw = yaml.safe_load(path.read_text())
    out: list[Company] = []
    for row in raw.get("companies", []):
        out.append(Company(
            name=row["name"], category=row["category"], ats=row.get("ats", "unsupported"),
            board=str(row.get("board", "")), hq_country=row.get("hq_country", ""),
            enabled=row.get("enabled", True), notes=row.get("notes", ""), options=row.get("options") or {},
        ))
    return out
