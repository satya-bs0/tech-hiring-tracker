# Tech Hiring Tracker

**A monthly, open-source snapshot of tech and AI job openings at top companies, pulled straight from their official career portals.**

Every month, a GitHub Action fetches every open role from ~60 companies (AI labs, Big Tech, AI/dev-tool startups and Indian product companies). It cleans the roles into one schema, classifies each one (tech or not, AI/ML or not, role family, seniority, fresher-friendly, skills) and publishes:

- a dated dataset (`data/YYYY-MM/jobs.csv` and `jobs.json`)
- summary stats and a month-over-month diff
- ready-to-share charts in 16:9 and 9:16

The focus is **India and remote roles**, with global data kept for India vs US comparisons.

Built by [@satyaexplains](https://instagram.com/satyaexplains), who teaches people how to become AI engineers.

## Latest numbers

<!-- STATS:START -->
### Snapshot: 2026-12 (collected 2026-12-01)

| Metric | Value |
|---|---|
| Open roles tracked | **23,244** across 56 companies |
| Tech roles | 14,317 (61.6% of all) |
| AI/ML roles | 3,071 (21.5% of tech roles) |
| Fresher-friendly tech roles | 674 (4.7%) |
| India roles | 2,513 (1,704 tech, 270 AI/ML) |
| US roles | 12,794 (8,177 tech, 1,923 AI/ML) |
| Remote roles | 3,711 (16.0%) |
| Top AI/ML hirers | Amazon (1076), NVIDIA (560), OpenAI (164), Anthropic (131), Mistral AI (105) |
| Most-asked AI/ML skills | Python, LLMs, Agents, C++, AWS, CUDA / GPU, System design, Java |

**Top insights** ([all 9](data/2026-12/insights.md)):

- **Only 1.0% of India tech openings are fresher-friendly.** 17 of 1,704 India tech roles are internships, new-grad or 0-year roles. In the US it is 3.2%.
- **The typical AI/ML job asks for 5 years of experience.** Median minimum years across 2,130 AI/ML postings that state a number. Only 44 (2.1%) ask for 0–1 years.
- **Python is in 62.0% of AI/ML job posts.** Most-mentioned skills in AI/ML postings: Python 62.0%, LLMs 48.7%, Agents 43.2%, C++ 31.2%, AWS 29.1%, CUDA / GPU 28.1%.

Coverage: 56 companies fetched OK, 0 empty, 0 failed, 28 not supported. Details: [`data/2026-12/run_report.json`](data/2026-12/run_report.json).

<p><img src="data/2026-12/charts/top_ai_hirers_landscape.png" width="49%"> <img src="data/2026-12/charts/india_vs_us_landscape.png" width="49%"></p>
<p><img src="data/2026-12/charts/top_skills_ai_landscape.png" width="49%"> <img src="data/2026-12/charts/seniority_landscape.png" width="49%"></p>

Files: [`jobs.csv`](data/2026-12/jobs.csv) · [`jobs.json`](data/2026-12/jobs.json) · [`insights.md`](data/2026-12/insights.md) · [`summary.json`](data/2026-12/summary.json) · [`changes.json`](data/2026-12/changes.json) · [charts](data/2026-12/charts/) (16:9 and 9:16)
<!-- STATS:END -->

## Run it yourself

```bash
git clone https://github.com/satya-bs0/tech-hiring-tracker.git && cd tech-hiring-tracker
uv venv && uv pip install -e ".[dev]"      # or: pip install -r requirements.txt && pip install -e .
jobtracker run                              # fetch + classify + summary + charts + README
```

Useful flags:

| Command | What it does |
|---|---|
| `jobtracker run --only Anthropic OpenAI` | Run on a few companies |
| `jobtracker run --month 2026-12` | Choose the output folder |
| `jobtracker run --desc-chars -1` | Keep full descriptions (default: first 300 chars, to keep the repo small) |
| `jobtracker run --no-llm` | Skip Claude refinement even if a key is set |
| `jobtracker detect` | Auto-detect / verify each company's ATS board |
| `jobtracker report 2026-12` | Rebuild summary, charts and README from a saved snapshot |
| `pytest -s` | Run the tests and print classifier accuracy on the labelled set |

### Optional: Claude classification

Set `ANTHROPIC_API_KEY` and install the extra (`uv pip install -e ".[llm]"`). Jobs the rules find ambiguous (no clear role family, or a borderline AI signal) are then re-checked by Claude. Results are cached in `data/cache/`, so unchanged jobs are never sent twice. In GitHub Actions, add the key as a repository secret named `ANTHROPIC_API_KEY`. Without it, everything still runs for free.

## Output files (per month)

| File | Contents |
|---|---|
| `jobs.csv`, `jobs.json` | One row per open job (schema below) |
| `insights.md` | 9–10 plain-language findings computed from the data, with caveats (top 3 also shown above) |
| `summary.json` | Counts by company, category, role family and seniority; top skills; India vs US; % AI; % fresher-friendly |
| `changes.json` | Month-over-month diff: new and closed roles, biggest hirers, AI/ML growth |
| `run_report.json` | Per-company fetch status (ok / empty / failed, with the error) plus the unsupported list |
| `charts/*.png` | Each chart in `_landscape` (1600×900) and `_vertical` (1080×1920) |

### Schema

`job_id, company, category, ats, title, department, locations, country, is_india, is_remote, employment_type, posted_at, url, salary, description_text, is_tech, is_ai_ml, role_family, seniority, min_years_experience, fresher_friendly, skills, snapshot_date, countries`

## Companies covered

The list lives in [`companies.yaml`](companies.yaml). Each run's [`run_report.json`](data/) shows which companies worked that month.

| ATS / source | How it's read |
|---|---|
| Greenhouse | `boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true` |
| Lever | `api.lever.co/v0/postings/{board}?mode=json` |
| Ashby | `api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true` |
| Workday | The JSON endpoint the career site itself calls (`/wday/cxs/{tenant}/{site}/jobs`), paged one country at a time |
| SmartRecruiters, Workable, Recruitee | Their public job-board endpoints |
| Amazon | `amazon.jobs/en/search.json` (allowed by robots.txt), tech job categories only |

**Not supported:** Google, Microsoft, Meta, Apple, TCS, Infosys, Wipro, HCLTech, Zomato, Swiggy, Flipkart, PhonePe and others. None of them has a stable public JSON endpoint, and this project does not scrape HTML. They are listed in `companies.yaml` with a reason.

## Methodology and limitations

See [METHODOLOGY.md](METHODOLOGY.md) for how classification works and what the numbers do and don't mean. In short:

- **Coverage is not the job market.** These are ~60 hand-picked companies. Big Tech and Indian IT services are under-represented because most of them have no public API.
- **Open postings, not hires.** One posting can mean several hires, and evergreen postings exist.
- **Non-tech Workday roles and all SmartRecruiters roles are classified from the title only.** Their list endpoints don't include descriptions. For tech-looking Workday roles we fetch each job's detail page, so skills and experience are still extracted.
- **The classification is rule-based** (keywords and regex), checked against a hand-labelled set in `tests/labelled_jobs.csv`. It will make mistakes on unusual titles.

## Ethics and data ownership

- **Only public endpoints.** No logins, no CAPTCHAs, no HTML scraping. These are the same feeds each company's own careers page uses.
- **Polite.** `robots.txt` is checked for every host. Requests are rate-limited to at most one per second per host, and send a clear User-Agent that points back to this repo.
- **No personal data.** Recruiter names, emails, phone numbers and social profile links are stripped from descriptions. Only job-level fields are kept.
- **The job data belongs to each employer.** This repo republishes public postings for research and education. Always apply through the official link in the `url` column. If you represent a listed company and want it removed, open an issue.

## License

The code is MIT licensed (see [LICENSE](LICENSE)). The job posting content belongs to the respective employers.
