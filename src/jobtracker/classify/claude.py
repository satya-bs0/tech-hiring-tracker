"""Optional LLM refinement, used only when ANTHROPIC_API_KEY is set (pip install 'tech-hiring-tracker[llm]').

Only *ambiguous* jobs are sent (rule-based family == 'Other', or borderline AI signal). Results are cached
on disk by content hash, so unchanged jobs are never re-classified in later months.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path

from ..models import Job
from .rules import TECH_FAMILIES, ai_signal

log = logging.getLogger(__name__)
MODEL = os.environ.get("JOBTRACKER_LLM_MODEL", "claude-haiku-5-5")
FAMILIES = sorted(TECH_FAMILIES | {"Product Manager", "Design", "Sales", "Marketing / Comms", "Finance",
                                   "Legal", "Recruiting / People", "Operations / Support", "Other"})
SENIORITY = ["intern", "fresher", "junior", "mid", "senior", "staff+"]

PROMPT = """Classify this job posting. Reply with ONLY a JSON object:
{{"role_family": one of {fams}, "is_ai_ml": true/false (is the role mainly about building or applying AI/ML),
"seniority": one of {sen}}}

Title: {title}
Department: {dept}
Description (truncated): {desc}"""


def _key(job: Job) -> str:
    return hashlib.sha256(f"{MODEL}|{job.title}|{job.description_text[:3000]}".encode()).hexdigest()


def _ambiguous(job: Job) -> bool:
    if job.role_family == "Other":
        return True
    if job.is_tech:
        _, hits = ai_signal(job.title, job.description_text)
        return 1 <= hits <= 3 and not job.is_ai_ml
    return False


def refine(jobs: list[Job], cache_path: Path, max_calls: int = 2000) -> int:
    """Refine ambiguous jobs in place. Returns number of API calls made."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return 0
    try:
        import anthropic
    except ImportError:
        log.warning("ANTHROPIC_API_KEY set but 'anthropic' not installed; skipping LLM classification")
        return 0
    client = anthropic.Anthropic()
    cache: dict[str, dict] = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    calls = 0
    for job in jobs:
        if not _ambiguous(job):
            continue
        k = _key(job)
        res = cache.get(k)
        if res is None:
            if calls >= max_calls:
                continue
            try:
                msg = client.messages.create(
                    model=MODEL, max_tokens=150,
                    messages=[{"role": "user", "content": PROMPT.format(
                        fams=FAMILIES, sen=SENIORITY, title=job.title, dept=job.department,
                        desc=job.description_text[:2500])}],
                )
                text = msg.content[0].text
                res = json.loads(text[text.index("{"): text.rindex("}") + 1])
                cache[k] = res
                calls += 1
            except Exception as e:  # never fail the run on a classification error
                log.warning("LLM classify failed for %s: %s", job.job_id, e)
                continue
        if res.get("role_family") in FAMILIES:
            job.role_family = res["role_family"]
            job.is_tech = job.role_family in TECH_FAMILIES
        job.is_ai_ml = bool(res.get("is_ai_ml")) and job.is_tech
        if res.get("seniority") in SENIORITY:
            job.seniority = res["seniority"]
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(cache))
    return calls
