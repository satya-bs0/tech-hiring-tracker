from jobtracker.insights import build_insights, render_markdown
from jobtracker.summarize import build_summary


def _job(i, company, country, tech=True, ai=False, fresher=False, years=None, title="Software Engineer",
         skills=(), remote=False, salary=""):
    return {"job_id": str(i), "company": company, "category": "AI Labs" if company == "Lab" else "Big Tech",
            "ats": "greenhouse", "title": title, "department": "", "locations": [country], "country": country,
            "countries": [country], "is_india": country == "India", "is_remote": remote, "employment_type": "",
            "posted_at": "", "url": "", "salary": salary, "description_text": "", "is_tech": tech, "is_ai_ml": ai,
            "role_family": "AI Engineer" if ai else "Software Engineer", "seniority": "mid",
            "min_years_experience": years, "fresher_friendly": fresher, "skills": list(skills),
            "snapshot_date": "2026-12-01"}


def test_insights_from_small_snapshot():
    jobs = [_job(1, "Lab", "United States", ai=True, years=5, skills=["Python", "LLMs"], remote=True, salary="$200K"),
            _job(2, "Lab", "India", ai=True, years=0, skills=["Python"], title="Forward Deployed Engineer"),
            _job(3, "Big", "India", fresher=True),
            _job(4, "Big", "United States", tech=False, title="Account Executive")]
    report = {"companies": [{"company": "Lab", "status": "ok"}, {"company": "Big", "status": "ok"}], "unsupported": []}
    summary = build_summary(jobs, report, "2026-12")
    ins = build_insights(jobs, summary, {"previous_month": None})
    titles = " | ".join(i["title"] for i in ins)
    assert "fresher-friendly" in titles
    assert "Python is in 100.0% of AI/ML job posts" in titles
    assert "1 open “Forward Deployed” roles" in titles
    md = render_markdown(ins, summary)
    assert md.startswith("# Insights: 2026-12") and "Read these with care" in md
