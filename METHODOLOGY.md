# Methodology

## Pipeline

1. **Fetch.** Each company in `companies.yaml` is read from its ATS's public JSON endpoint ([`src/jobtracker/fetchers/`](src/jobtracker/fetchers/)). Companies are fetched in parallel, but each host gets at most one request per second, and `robots.txt` is honoured. If one company fails, the failure is recorded in `run_report.json` and the run continues.
2. **Normalize** ([`normalize.py`](src/jobtracker/normalize.py)). This step:
   - converts HTML to text
   - strips PII (emails, phone numbers, social links, "Recruiter: …" lines)
   - splits multi-location strings
   - resolves each location to a country with a keyword and city list
   - sets `is_india` (any location in India) and `is_remote` (the ATS remote flag, or "remote" in the location or title)
3. **Classify** ([`classify/rules.py`](src/jobtracker/classify/rules.py)). The rules use the full description, which is truncated only when the files are written.
4. **Summarize**, **diff** against the previous month, render **charts**, and update the **README**.

## Classification rules

| Field | How it's decided |
|---|---|
| `role_family` | Ordered regex on the title; the first match wins. Titles containing an engineering noun (engineer, developer, scientist…) check tech families first, so "Software Engineer, Billing" is not Finance. If the title gives no signal, the department is used. |
| `is_tech` | `role_family` is an engineering, data, ML, research, security, infra, QA, hardware or solutions family. Product, design, sales, marketing, recruiting, finance, legal and ops are non-tech. |
| `is_ai_ml` | A tech role **and** one of: the title mentions AI/ML terms (AI, ML, LLM, NLP, computer vision, inference, research scientist…); the family is AI Engineer, ML Engineer or Research Scientist; or the description mentions at least 4 distinct strong AI terms (PyTorch, fine-tuning, LLMs…). A sales role at an AI lab is **not** an AI/ML role. |
| `seniority` | Title first: intern, then staff+ (staff, principal, director, VP, head of…), then fresher (new grad, new college grad, entry level, campus, trainee…), then senior, then junior (junior, associate, SDE-1, Engineer I…). If the title is silent, years of experience decide: 0 → fresher, 1–2 → junior, 3–5 → mid, 6–11 → senior, 12+ → staff+. If both are missing, the job is labelled mid. |
| `min_years_experience` | The smallest "N years … experience" (or "N+ years", "N–M years") found near the word "experience". |
| `fresher_friendly` | The role is intern or fresher, or junior with ≤1 year required, or junior/mid with an explicit ≤1-year requirement. |
| `skills` | A fixed dictionary of ~50 skills matched by regex in the title and description. A company's own product name is not counted as a skill (Databricks job posts mention Databricks). |

**Accuracy.** `tests/labelled_jobs.csv` has 101 hand-labelled titles. Run `pytest -s tests/test_classifier_accuracy.py` to see accuracy per field. The rules were tuned while looking at this set, so treat its score as an upper bound. Real-world accuracy is lower, especially for unusual titles.

**Optional LLM pass.** When `ANTHROPIC_API_KEY` is set, ambiguous jobs are re-labelled by Claude (`classify/claude.py`). Ambiguous means the family is "Other", or the job is a tech role with a borderline AI signal. Results are cached by a hash of the title and description.

## Known limitations

- **Selection bias.** Only companies with a public ATS endpoint can be tracked. That over-represents US startups and under-represents Big Tech, Indian IT services and many Indian product companies.
- **Workday** list endpoints have no descriptions. We make one extra detail request per job, but only for roles whose title already looks like tech (`options.descriptions: tech`). That keeps the monthly run to about an hour. Those roles get full skills, years of experience and exact posting dates. Non-tech Workday roles are classified from the title only and have no skills. Workday also caps a single query at ~2,000 results. We page one country at a time to get past the cap, and any remaining truncation is noted in `run_report.json`.
- **Amazon** is limited to tech job categories, and to 10,000 results per category.
- **`posted_at`** is the ATS publish date. Workday only gives relative dates ("Posted 30+ Days Ago"), so older Workday postings have no exact date.
- **Salary** appears only when the employer publishes it. US pay-transparency laws make it far more common for US roles.
- **Duplicates.** A role posted once per city is counted once per posting, as the employer lists it.
