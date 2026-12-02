"""Fetchers parse recorded-shape payloads (no network)."""
from jobtracker.fetchers.ashby import fetch_ashby
from jobtracker.fetchers.greenhouse import fetch_greenhouse
from jobtracker.fetchers.lever import fetch_lever
from jobtracker.models import Company


class FakeClient:
    def __init__(self, payload):
        self.payload = payload

    def get_json(self, url, **kw):
        return self.payload


C = Company(name="Acme", category="AI Labs", ats="x", board="acme")


def test_greenhouse():
    jobs = fetch_greenhouse(FakeClient({"jobs": [{"id": 1, "title": "ML Engineer ", "location": {"name": "Pune, India"},
        "departments": [{"name": "Eng"}], "first_published": "2026-11-01", "absolute_url": "u",
        "content": "&lt;p&gt;PyTorch&lt;/p&gt;"}]}), C)
    assert jobs[0].title == "ML Engineer" and jobs[0].locations == ["Pune, India"] and jobs[0].description_text == "PyTorch"


def test_lever():
    jobs = fetch_lever(FakeClient([{"id": "a", "text": "SDE 1", "categories": {"location": "Bangalore", "commitment": "Full-time"},
        "createdAt": 1764547200000, "hostedUrl": "u", "descriptionPlain": "Java", "lists": [], "workplaceType": "remote"}]), C)
    assert jobs[0].is_remote and jobs[0].posted_at.startswith("2025-12-01") and jobs[0].employment_type == "Full-time"


def test_ashby_skips_unlisted_and_keeps_salary():
    jobs = fetch_ashby(FakeClient({"jobs": [
        {"id": "1", "title": "AI Engineer", "location": "Remote", "isRemote": True, "jobUrl": "u", "isListed": True,
         "compensation": {"compensationTierSummary": "$200K – $250K"}},
        {"id": "2", "title": "Hidden", "isListed": False}]}), C)
    assert len(jobs) == 1 and jobs[0].salary == "$200K – $250K" and jobs[0].is_remote
