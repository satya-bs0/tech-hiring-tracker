from jobtracker.countries import resolve_country
from jobtracker.models import Job
from jobtracker.normalize import normalize
from jobtracker.text import html_to_text, scrub_pii


def test_resolve_country():
    assert resolve_country("Bengaluru, Karnataka, India") == "India"
    assert resolve_country("San Francisco, CA") == "United States"
    assert resolve_country("Indianapolis, IN") == "United States"
    assert resolve_country("Remote - US") == "United States"
    assert resolve_country("London, UK") == "United Kingdom"
    assert resolve_country("Mars Base") == ""


def test_pii_scrubbed():
    s = scrub_pii("Contact jane.doe@example.com or +91 98765 43210. Recruiter: Jane Doe\nSalary 2024-2025")
    assert "example.com" not in s and "98765" not in s and "Jane Doe" not in s
    assert "2024-2025" in s


def test_html_to_text_greenhouse_escaped():
    assert html_to_text("&lt;p&gt;Hello &amp;amp; welcome&lt;/p&gt;", escaped=True) == "Hello & welcome"


def test_normalize_india_and_remote():
    j = normalize(Job(job_id="1", company="X", category="c", ats="a", title="Engineer",
                      locations=["Remote - India; Bangalore"]), "2026-12-01")
    assert j.is_india and j.is_remote and j.country == "India"
    assert j.locations == ["Remote - India", "Bangalore"]
