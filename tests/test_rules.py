import pytest

from jobtracker.classify.rules import classify_rules, extract_min_years, extract_skills, role_family
from jobtracker.models import Job


@pytest.mark.parametrize("text,expected", [
    ("You have 3+ years of experience in Python.", 3),
    ("Minimum of 5 years of relevant experience", 5),
    ("2-4 years of experience building APIs", 2),
    ("Experience: 0-1 years", 0),
    ("We are a 10 year old company.", None),
    ("No numbers here", None),
])
def test_min_years(text, expected):
    assert extract_min_years(text) == expected


def test_tech_title_beats_business_keyword():
    assert role_family("Software Engineer, Billing Platform") == "Software Engineer"
    assert role_family("Full Stack Engineer, Sales Platform") == "Software Engineer"
    assert role_family("Enterprise Account Executive") == "Sales"


def test_skills_ignore_verb_excel_and_own_company():
    assert "Excel" not in extract_skills("x", "you will excel at shipping", "Acme")
    assert "Databricks" not in extract_skills("x", "Join Databricks to work on Spark", "Databricks")
    assert "Spark" in extract_skills("x", "Join Databricks to work on Spark", "Databricks")


def test_sales_role_at_ai_company_is_not_ai_role():
    j = classify_rules(Job(job_id="1", company="OpenAI", category="AI Labs", ats="ashby",
                           title="Account Executive, Strategics",
                           description_text="Sell LLMs, generative AI, machine learning, deep learning, PyTorch"))
    assert not j.is_tech and not j.is_ai_ml


def test_fresher_friendly():
    j = classify_rules(Job(job_id="1", company="X", category="c", ats="a", title="Software Engineer - New Grad"))
    assert j.seniority == "fresher" and j.fresher_friendly


def test_headline_years_beat_smaller_sub_requirement():
    text = "- 3+ years of professional software development experience\n- 1+ years of experience with AWS"
    assert extract_min_years(text) == 3


def test_level_ii_is_mid_and_one_year_is_not_fresher_friendly():
    j = classify_rules(Job(job_id="1", company="X", category="c", ats="a", title="Software Development Engineer II",
                           description_text="1+ years of experience with Java"))
    assert j.seniority == "mid" and not j.fresher_friendly
