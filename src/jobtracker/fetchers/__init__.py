"""One fetcher per ATS. Each returns partially-filled Job objects; normalize.py finishes them."""
from __future__ import annotations

from collections.abc import Callable

from ..http import Client
from ..models import Company, Job
from .amazon import fetch_amazon
from .ashby import fetch_ashby
from .greenhouse import fetch_greenhouse
from .lever import fetch_lever
from .recruitee import fetch_recruitee
from .smartrecruiters import fetch_smartrecruiters
from .workable import fetch_workable
from .workday import fetch_workday

FETCHERS: dict[str, Callable[[Client, Company], list[Job]]] = {
    "greenhouse": fetch_greenhouse,
    "lever": fetch_lever,
    "ashby": fetch_ashby,
    "workday": fetch_workday,
    "smartrecruiters": fetch_smartrecruiters,
    "workable": fetch_workable,
    "recruitee": fetch_recruitee,
    "amazon": fetch_amazon,
}
