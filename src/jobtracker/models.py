from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from typing import Any


@dataclass
class Company:
    name: str
    category: str
    ats: str
    board: str = ""
    hq_country: str = ""
    enabled: bool = True
    notes: str = ""
    options: dict[str, Any] = field(default_factory=dict)


@dataclass
class Job:
    job_id: str
    company: str
    category: str
    ats: str
    title: str
    department: str = ""
    locations: list[str] = field(default_factory=list)
    country: str = ""
    is_india: bool = False
    is_remote: bool = False
    employment_type: str = ""
    posted_at: str = ""
    url: str = ""
    salary: str = ""
    description_text: str = ""
    # classification
    is_tech: bool = False
    is_ai_ml: bool = False
    role_family: str = "Other"
    seniority: str = "mid"
    min_years_experience: int | None = None
    fresher_friendly: bool = False
    skills: list[str] = field(default_factory=list)
    snapshot_date: str = ""
    # extras kept for analysis (country list for India-vs-US comparisons)
    countries: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def field_names(cls) -> list[str]:
        return [f.name for f in fields(cls)]
