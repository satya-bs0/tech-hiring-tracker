"""Rule-based classifier: title + description keywords and regexes. Free, deterministic, no network."""
from __future__ import annotations

import re

from ..models import Job

# ---- role families (first match wins; order matters) ---------------------------------------------
TECH_FAMILIES = {
    "AI Engineer", "ML Engineer", "Research Scientist", "Data Scientist", "Data Engineer", "Data Analyst",
    "Software Engineer", "DevOps / SRE / Infra", "Security Engineer", "QA / Test Engineer",
    "Engineering Manager", "Solutions / Forward Deployed Engineer", "Hardware / Embedded Engineer",
}
FAMILIES: list[tuple[str, str]] = [
    ("Recruiting / People", r"\b(recruit|talent acquisition|sourcer|people partner|hr business|human resources|people operations|people ops|compensation|payroll|workplace experience|executive assistant|chief of staff)"),
    ("Legal", r"\b(counsel|legal|attorney|paralegal|compliance|privacy officer|regulatory|trust & safety policy|policy)\b"),
    ("Finance", r"\b(account(?:ant|ing)|financ|controller|payroll|treasury|tax|audit|fp&a|procurement|billing|credit risk|underwrit|collections?)\b"),
    ("Solutions / Forward Deployed Engineer", r"\b(solutions? (?:engineer|architect|consultant)|forward.deployed|sales engineer|customer engineer|technical account|support engineer|implementation engineer|technical consultant|field engineer|developer advocate|developer relations|devrel|technical writer|deployment strategist)\b"),
    ("Sales", r"\b(account executive|account manager|sales|business development|bdr|sdr|revenue|partnerships?|customer success|go.to.market|gtm|territory|enterprise rep|area manager|relationship manager|channel)\b"),
    ("Design", r"\b(designer|ux|ui/ux|(?:ux|user|experience|design) research(?:er)?|user experience|product design|visual design|creative director|illustrator|brand design)\b"),
    ("Marketing / Comms", r"\b(marketing|brand|content (?:writer|strategist|designer|marketer)|communications|public relations|pr manager|community manager|growth marketing|copywriter|social media|events?)\b"),
    ("Product Manager", r"\b(product manager|product management|product owner|program manager|technical program|tpm|head of product|product lead|group product)\b"),
    ("Research Scientist", r"\b((?<!quantitative )researcher|research intern(?:ship)?|ai research|research scientist|research engineer|applied scientist|research fellow|scientist,|research lead|research resident|member of technical staff.*research)\b"),
    ("AI Engineer", r"\b(ai engineer|ai/ml engineer|applied ai|generative ai|genai|gen ai|llm|prompt engineer|agent(?:ic)? engineer|ai (?:software|solutions|platform|infrastructure) engineer|ai developer|conversational ai|ai/ml (?:software|platform)|ai agent)\b"),
    ("ML Engineer", r"\b(machine learning|ml engineer|mlops|ml platform|ml infrastructure|deep learning|computer vision|nlp|natural language|speech|recommendation|ranking engineer|ml/ai|ml ops|inference engineer|model (?:training|serving|optimization))\b"),
    ("Data Scientist", r"\b(data scien|decision scien|quantitative researcher|applied statistic|statistician|econometric)"),
    ("Data Engineer", r"\b(data engineer|analytics engineer|etl|data platform|data infrastructure|big data|data pipeline|database engineer|database administrator|dba|data architect|data warehouse)\b"),
    ("Data Analyst", r"\b(data analyst|business analyst|analytics|bi analyst|business intelligence|insights analyst|reporting analyst|product analyst)\b"),
    ("Security Engineer", r"\b(security engineer|appsec|application security|infosec|information security|security analyst|detection (?:and|&) response|threat|penetration|red team|cryptograph|security researcher|soc analyst|cloud security|security architect)\b"),
    ("QA / Test Engineer", r"\b(qa|quality assurance|test engineer|sdet|software development engineer in test|test automation|quality engineer)\b"),
    ("DevOps / SRE / Infra", r"\b(devops|site reliability|sre|infrastructure engineer|platform engineer|cloud engineer|systems engineer|network engineer|production engineer|reliability engineer|kubernetes|observability|release engineer|build engineer|storage engineer|systems administrator|it engineer|gpu infrastructure|cluster)\b"),
    ("Hardware / Embedded Engineer", r"\b(hardware|embedded|firmware|silicon|asic|fpga|rtl|verification engineer|electrical engineer|mechanical engineer|manufacturing engineer|chip|circuit|photonics|robotics engineer|physical design|analog|mixed.signal|power engineer|thermal)\b"),
    ("Engineering Manager", r"\b(engineering manager|head of engineering|vp of engineering|vice president,? (?:of )?engineering|director of engineering|vp(?:,)? engineering|software development manager|engineering director|manager, (?:software )?engineering|engineering lead|cto|tech lead manager)\b"),
    ("Software Engineer", r"\b(software|swe|sde|developer|full.?stack|front.?end|back.?end|web engineer|mobile engineer|ios engineer|android engineer|member of technical staff|mts|programmer|technical lead|tech lead|compiler|kernels?|software development|devtech|java|python|golang|rust|c\+\+|\.net|react|node|backend|frontend|engineer(?:ing)?)\b"),
    ("Operations / Support", r"\b(operations|support|logistics|supply chain|warehouse|facilities|office|coordinator|specialist|administrator|assistant|associate|technician|driver|customer service|agent|representative|trainer|analyst)\b"),
]
_FAMILIES = [(n, re.compile(p, re.I)) for n, p in FAMILIES]

# Titles with 'engineer' but which we deliberately keep non-tech (e.g. sales engineer handled above).
_AI_TITLE = re.compile(
    r"\b(ai|a\.i\.|ml|machine learning|deep learning|llm|llms|nlp|computer vision|generative|genai|gen ai|"
    r"neural|reinforcement learning|foundation model|diffusion|speech|multimodal|agentic|rag|alignment|"
    r"interpretability|inference|pretraining|post.?training|data scien\w*|applied scien\w*|research scien\w*|"
    r"research engineer|mlops)\b", re.I)
_AI_DESC_STRONG = [
    r"machine learning", r"deep learning", r"\bllms?\b", r"large language model", r"neural network",
    r"generative ai", r"\bnlp\b", r"computer vision", r"reinforcement learning", r"\bpytorch\b",
    r"\btensorflow\b", r"foundation model", r"\btransformers?\b", r"fine.?tun", r"\brag\b",
    r"retrieval.augmented", r"\bgpu", r"model training", r"\bmlops\b", r"diffusion model",
]
_AI_DESC = [re.compile(p, re.I) for p in _AI_DESC_STRONG]

# ---- seniority ----------------------------------------------------------------------------------
_RE_INTERN = re.compile(r"\b(intern|internship|co-?op|apprentice|working student|werkstudent)\b", re.I)
_RE_FRESHER_TITLE = re.compile(
    r"\b(new grad(?:uate)?s?|new college grad(?:uate)?s?|college grad(?:uate)?s?|university grad(?:uate)?s?|graduate (?:engineer|software|developer|program|scheme|trainee|analyst)|early career|"
    r"entry.?level|campus|fresher|trainee|university grad|recent grad(?:uate)?s?|class of 20\d\d|rotational|"
    r"associate (?:software|engineer|developer|data|machine|ml|ai|product))\b", re.I)
_RE_FRESHER_DESC = re.compile(
    r"\b(freshers?|new grads?|recent graduates?|entry.?level|0\s*[-–to]+\s*1\s*years?|no (?:prior )?experience (?:required|needed)|early career)\b", re.I)
_RE_JUNIOR = re.compile(r"\b(junior|jr\.?|associate|engineer i|engineer 1|sde[- ]?1|sde i|swe i|level 1|l3|ic1|ic2|grade 1)\b|\b(?:engineer|developer|scientist|analyst|sde|swe)\s*(?:i|1)\b(?!\w)", re.I)
_RE_SENIOR = re.compile(r"\b(senior|sr\.?|lead|sde[- ]?3|sde iii|engineer iii|engineer 3|l5|ic4|ic5|engineering manager|senior manager|group manager)\b", re.I)
_RE_LEVEL2 = re.compile(r"\b(?:engineer|developer|dev|sde|swe|scientist|analyst)\s*(?:ii|2)\b|\bsde[- ]?2\b", re.I)
_RE_STAFF = re.compile(
    r"\b((?<!technical )staff|principal|distinguished|fellow|director|vp|vice president|head of|chief|cto|"
    r"engineer iv|engineer 4|sde[- ]?4|l6|l7|ic6|ic7|svp|evp|general manager|managing partner)\b", re.I)

_YEARS_PATTERNS = [
    re.compile(r"(\d{1,2})\s*(?:\+|plus)?\s*(?:[-–—]|to)\s*(\d{1,2})\s*\+?\s*years?", re.I),
    re.compile(r"(?:minimum|min\.?|at least|over|more than)\s*(?:of\s*)?(\d{1,2})\s*\+?\s*years?", re.I),
    re.compile(r"(\d{1,2})\s*\+\s*years?", re.I),
    re.compile(r"(\d{1,2})\s*years?(?:['’]s)?\s*(?:of|’s)?\s*(?:[\w/&,\- ]{0,50}?)\s*experience", re.I),
    re.compile(r"experience[^.\n]{0,40}?(\d{1,2})\s*\+?\s*years?", re.I),
]


def extract_min_years(text: str) -> int | None:
    """Years of experience asked for: the FIRST 'N years ... experience' mention in the text.

    Postings lead with the headline requirement ("3+ years of professional experience") and only later
    add smaller sub-requirements ("1+ years with AWS"), so the first mention beats the minimum.
    """
    found: list[tuple[int, int]] = []
    for pat in _YEARS_PATTERNS:
        for m in pat.finditer(text):
            span = text[max(0, m.start() - 60): m.end() + 80].lower()
            if "experience" not in span and "exp" not in span:
                continue
            n = int(m.group(1))
            if 0 <= n <= 25:
                found.append((m.start(1), n))
    return min(found)[1] if found else None


def _seniority_from_years(y: int | None) -> str | None:
    if y is None:
        return None
    if y == 0:
        return "fresher"
    if y <= 2:
        return "junior"
    if y <= 5:
        return "mid"
    if y <= 11:
        return "senior"
    return "staff+"


def classify_seniority(title: str, text: str, years: int | None) -> str:
    t = title
    if _RE_INTERN.search(t):
        return "intern"
    if _RE_STAFF.search(t):
        return "staff+"
    if _RE_FRESHER_TITLE.search(t) and not re.search(r"\bsenior\b", t, re.I):
        return "fresher"
    if _RE_SENIOR.search(t):
        return "senior"
    if _RE_LEVEL2.search(t):
        return "mid"
    if _RE_JUNIOR.search(t):
        return "junior"
    by_years = _seniority_from_years(years)
    if by_years:
        return by_years
    if _RE_FRESHER_DESC.search(text[:4000]):
        return "fresher"
    return "mid"


# ---- skills -------------------------------------------------------------------------------------
SKILLS: dict[str, str] = {
    "Python": r"\bpython\b", "SQL": r"\bsql\b|\bpostgres(?:ql)?\b|\bmysql\b", "PyTorch": r"\bpytorch\b",
    "TensorFlow": r"\btensorflow\b", "JAX": r"\bjax\b", "scikit-learn": r"scikit.learn|\bsklearn\b",
    "Pandas": r"\bpandas\b", "NumPy": r"\bnumpy\b", "LLMs": r"\bllms?\b|large language model",
    "RAG": r"\brag\b|retrieval.augmented", "Fine-tuning": r"fine.?tun", "Prompt engineering": r"prompt engineering",
    "LangChain": r"\blangchain\b|\blanggraph\b|\bllamaindex\b", "Hugging Face": r"hugging ?face|\btransformers\b",
    "Vector databases": r"vector (?:database|db|store|search)|\bpinecone\b|\bweaviate\b|\bfaiss\b|\bchroma\b",
    "NLP": r"\bnlp\b|natural language processing", "Computer vision": r"computer vision|\bopencv\b",
    "Reinforcement learning": r"reinforcement learning|\brlhf\b", "MLOps": r"\bmlops\b|\bmlflow\b|\bkubeflow\b",
    "CUDA / GPU": r"\bcuda\b|\bgpus?\b|triton kernel", "Spark": r"\bpyspark\b|\bapache spark\b|\bspark\b",
    "Airflow": r"\bairflow\b", "dbt": r"\bdbt\b", "Kafka": r"\bkafka\b", "Snowflake": r"\bsnowflake\b",
    "Databricks": r"\bdatabricks\b", "BigQuery": r"\bbigquery\b", "Kubernetes": r"\bkubernetes\b|\bk8s\b",
    "Docker": r"\bdocker\b", "Terraform": r"\bterraform\b", "AWS": r"\baws\b|amazon web services",
    "GCP": r"\bgcp\b|google cloud", "Azure": r"\bazure\b", "Linux": r"\blinux\b",
    "Java": r"\bjava\b(?!\s*script)", "JavaScript": r"\bjavascript\b|\bnode\.?js\b", "TypeScript": r"\btypescript\b",
    "React": r"\breact(?:\.js|js)?\b", "Go": r"\bgolang\b|\bgo (?:developer|programming|language)\b",
    "Rust": r"\brust\b", "C++": r"c\+\+", "Scala": r"\bscala\b", "Kotlin": r"\bkotlin\b", "Swift": r"\bswift\b",
    "REST / GraphQL": r"\brest(?:ful)?\b|\bgraphql\b", "Microservices": r"microservices?",
    "System design": r"system design|distributed systems?", "Git / CI-CD": r"\bci/cd\b|\bgithub actions\b|\bjenkins\b",
    "Statistics": r"\bstatistic(?:s|al)\b", "A/B testing": r"a/b test|experimentation",
    "Tableau / Power BI": r"\btableau\b|power ?bi|\blooker\b",
    "Excel": r"(?-i:\bExcel\b)(?!\s+(?:at|in|as|when|with|on)\b)|microsoft excel|spreadsheets?",
    "Evaluation (evals)": r"\bevals?\b|\bevaluation (?:framework|harness|pipeline)",
    "Agents": r"\bai agents?\b|agentic|\bmcp\b|tool use",
}
_SKILLS = {k: re.compile(p, re.I) for k, p in SKILLS.items()}


def extract_skills(title: str, text: str, company: str = "") -> list[str]:
    """Skills mentioned in the posting; a company's own product name is not counted as a skill."""
    blob = f"{title}\n{text}"
    own = company.lower()
    return [k for k, rx in _SKILLS.items() if rx.search(blob) and k.lower() not in own]


# ---- main ---------------------------------------------------------------------------------------
_TECH_NOUN = re.compile(r"\b(engineer|engineering|developer|scientist|researcher|architect|sde|swe|sdet|programmer|devops|sre)\b", re.I)
_BUSINESS_FIRST = {"Recruiting / People", "Legal", "Finance", "Sales", "Marketing / Comms"}


def role_family(title: str, department: str = "") -> str:
    families = _FAMILIES
    if _TECH_NOUN.search(title) and not re.search(r"\b(sales|solutions?|customer|account|field|support|partner)\s+(engineer|architect)", title, re.I):
        # "Software Engineer, Billing Platform" is engineering, not Finance
        families = [f for f in _FAMILIES if f[0] not in _BUSINESS_FIRST] + [f for f in _FAMILIES if f[0] in _BUSINESS_FIRST]
    for name, rx in families:
        if rx.search(title):
            # "Engineer" titles that hit a business bucket first are rare; guard the common clash.
            return name
    # Title carried no signal: fall back to the department label.
    if _AI_TITLE.search(title) and not re.search(r"\b(manager|director|lead|head|specialist|strategist|counsel)\b", title, re.I):
        # e.g. "AI Infra Intern", "GenAI Researcher Intern": AI-specific but no role noun
        return "AI Engineer" if re.search(r"\b(ai|llm|genai|generative|agent)", title, re.I) else "ML Engineer"
    if department:
        for name, rx in _FAMILIES[:-1]:
            if name in ("Software Engineer", "Operations / Support"):
                continue
            if rx.search(department) and name not in TECH_FAMILIES:
                return name
        if re.search(r"engineering|technology|\bit\b|infrastructure", department, re.I):
            return "Software Engineer"
    return "Other"


def ai_signal(title: str, text: str) -> tuple[bool, int]:
    """(title mentions AI/ML, number of distinct strong AI terms in the description)."""
    hits = sum(1 for rx in _AI_DESC if rx.search(text))
    return bool(_AI_TITLE.search(title)), hits


def classify_rules(job: Job) -> Job:
    title, text = job.title, job.description_text
    fam = role_family(title, job.department)
    years = extract_min_years(text)
    job.min_years_experience = years
    job.seniority = classify_seniority(title, text, years)
    job.role_family = fam
    job.is_tech = fam in TECH_FAMILIES
    title_ai, hits = ai_signal(title, text)
    # AI/ML role: tech role whose title says so, an ML-ish family, or a tech role with a clearly AI-heavy description
    job.is_ai_ml = job.is_tech and (
        title_ai or fam in ("AI Engineer", "ML Engineer", "Research Scientist") or hits >= 4
    )
    if job.is_ai_ml and fam in ("Software Engineer", "Data Engineer") and title_ai:
        # e.g. "AI Software Engineer": promote to AI Engineer for reporting
        job.role_family = "AI Engineer" if re.search(r"\bai\b|llm|generative|agent", title, re.I) else "ML Engineer"
    job.skills = extract_skills(title, text, job.company)
    # Fresher-friendly: interns/new grads, or an explicit 0-year requirement, or a junior title with no
    # stated experience. "1+ years" is NOT counted as fresher-friendly.
    job.fresher_friendly = job.seniority in ("intern", "fresher") or years == 0 or (
        job.seniority == "junior" and years is None and bool(_RE_JUNIOR.search(title))
    )
    return job
