from __future__ import annotations

import re

from .countries import is_remote_text, resolve_country, split_locations
from .models import Job
from .text import scrub_pii


def normalize(job: Job, snapshot_date: str) -> Job:
    """Clean text, strip PII, resolve countries and remote flag. Idempotent."""
    job.title = scrub_pii(job.title)[:300]
    job.description_text = scrub_pii(job.description_text)
    # one string may hold several locations ("A; B")
    locs: list[str] = []
    for raw in job.locations:
        locs.extend(split_locations(raw))
    job.locations = list(dict.fromkeys(locs))
    countries = [c for c in (resolve_country(l) for l in job.locations) if c]
    if job.country and not countries:  # fetcher-provided hint (e.g. Ashby address)
        hinted = resolve_country(job.country)
        if hinted:
            countries = [hinted]
    job.countries = list(dict.fromkeys(countries))
    job.country = job.countries[0] if job.countries else ""
    job.is_india = "India" in job.countries
    job.is_remote = bool(job.is_remote) or any(is_remote_text(l) for l in job.locations) or bool(
        re.search(r"\bremote\b", job.title, re.I)
    )
    job.snapshot_date = snapshot_date
    return job
