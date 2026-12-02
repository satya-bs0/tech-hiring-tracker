"""Heuristic location -> country resolution (no external geodata)."""
from __future__ import annotations

import re

US_STATES = (
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND "
    "OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC"
).split()
_US_STATE_RE = re.compile(r"(?:,|\s-)\s*(?:" + "|".join(US_STATES) + r")\b(?!\w)")

# country -> lowercase tokens (matched on word boundaries)
_TOKENS: dict[str, list[str]] = {
    "India": ["india", "bengaluru", "bangalore", "hyderabad", "mumbai", "pune", "gurgaon", "gurugram", "noida",
              "chennai", "new delhi", "delhi", "kolkata", "ahmedabad", "jaipur", "kochi", "coimbatore",
              "thiruvananthapuram", "indore", "chandigarh", "mysuru", "mysore", "bhubaneswar", "tamil nadu",
              "karnataka", "maharashtra", "telangana", "haryana", "uttar pradesh", "navi mumbai", "lucknow",
              "nagpur", "vadodara", "surat", "visakhapatnam", "bihar", "patna", "punjab", "ludhiana",
              "kerala", "gujarat", "rajasthan", "west bengal", "odisha", "andhra pradesh", "goa", "mohali", "trivandrum"],
    "United States": ["united states", "usa", "u.s.", "san francisco", "new york", "seattle", "austin", "boston",
                      "chicago", "los angeles", "mountain view", "palo alto", "sunnyvale", "menlo park",
                      "redwood city", "san jose", "santa clara", "cupertino", "denver", "atlanta", "washington dc",
                      "washington, d.c.", "bellevue", "kirkland", "san mateo", "south san francisco", "miami",
                      "dallas", "houston", "san diego", "portland", "pittsburgh", "cambridge, ma", "remote - us",
                      "us-remote", "us remote", "remote (us)", "alabama", "alaska", "arizona", "arkansas", "california",
                      "colorado", "connecticut", "delaware", "florida", "hawaii", "idaho", "illinois", "indiana",
                      "iowa", "kansas", "kentucky", "louisiana", "maine", "maryland", "massachusetts", "michigan",
                      "minnesota", "mississippi", "missouri", "montana", "nebraska", "nevada", "new hampshire",
                      "new jersey", "new mexico", "north carolina", "north dakota", "ohio", "oklahoma", "oregon",
                      "pennsylvania", "rhode island", "south carolina", "south dakota", "tennessee", "texas", "utah",
                      "vermont", "virginia", "district of columbia", "sf bay area", "bay area", "washington d.c.", "west virginia", "wisconsin", "wyoming", "mclean",
                      "philadelphia", "santa clara", "durham", "raleigh", "salt lake city", "phoenix", "nashville"],
    "United Kingdom": ["united kingdom", "uk", "u.k.", "london", "england", "scotland", "manchester", "edinburgh",
                       "cambridge, uk", "oxford", "bristol"],
    "Canada": ["canada", "toronto", "vancouver", "montreal", "ottawa", "calgary", "waterloo"],
    "Germany": ["germany", "berlin", "munich", "hamburg", "frankfurt", "cologne"],
    "France": ["france", "paris", "lyon"],
    "Ireland": ["ireland", "dublin"],
    "Netherlands": ["netherlands", "amsterdam", "rotterdam", "the hague"],
    "Switzerland": ["switzerland", "zurich", "zürich", "geneva", "lausanne"],
    "Spain": ["spain", "madrid", "barcelona"],
    "Poland": ["poland", "warsaw", "krakow", "kraków", "wroclaw"],
    "Sweden": ["sweden", "stockholm"],
    "Israel": ["israel", "tel aviv", "tel-aviv", "herzliya", "haifa"],
    "Singapore": ["singapore"],
    "Japan": ["japan", "tokyo", "osaka"],
    "South Korea": ["south korea", "korea", "seoul"],
    "China": ["china", "beijing", "shanghai", "shenzhen", "hong kong"],
    "Australia": ["australia", "sydney", "melbourne", "brisbane"],
    "Brazil": ["brazil", "são paulo", "sao paulo"],
    "Mexico": ["mexico", "mexico city"],
    "UAE": ["united arab emirates", "uae", "dubai", "abu dhabi"],
    "Taiwan": ["taiwan", "taipei"],
    "Vietnam": ["vietnam", "ho chi minh", "hanoi"],
    "Philippines": ["philippines", "manila"],
    "Romania": ["romania", "bucharest"],
    "Serbia": ["serbia", "belgrade"],
    "Costa Rica": ["costa rica", "san josé, costa rica"],
    "Czech Republic": ["czech republic", "czechia", "prague", "brno"],
    "Belgium": ["belgium", "brussels"],
    "Austria": ["austria", "vienna"],
    "Hungary": ["hungary", "budapest"],
    "Malaysia": ["malaysia", "kuala lumpur", "penang"],
    "Indonesia": ["indonesia", "jakarta"],
    "Thailand": ["thailand", "bangkok"],
    "Saudi Arabia": ["saudi arabia", "riyadh"],
    "Turkey": ["turkey", "türkiye", "istanbul"],
    "Chile": ["chile", "santiago"],
    "New Zealand": ["new zealand", "auckland"],
    "Greece": ["greece", "athens"],
    "Egypt": ["egypt", "cairo"],
    "Ukraine": ["ukraine", "kyiv"],
    "Estonia": ["estonia", "tallinn"],
    "Luxembourg": ["luxembourg"],
    "Slovakia": ["slovakia", "bratislava"],
    "Morocco": ["morocco", "casablanca"],
    "Kuwait": ["kuwait"],
    "Qatar": ["qatar", "doha"],
    "Jordan": ["jordan", "amman"],
    "Lithuania": ["lithuania", "vilnius"],
    "Uzbekistan": ["uzbekistan", "tashkent"],
    "Peru": ["peru", "lima"],
    "Pakistan": ["pakistan", "karachi", "lahore"],
    "Bangladesh": ["bangladesh", "dhaka"],
    "Sri Lanka": ["sri lanka", "colombo"],
    "Armenia": ["armenia", "yerevan"],
    "Portugal": ["portugal", "lisbon"],
    "Italy": ["italy", "milan", "rome"],
    "Denmark": ["denmark", "copenhagen"],
    "Finland": ["finland", "helsinki"],
    "Norway": ["norway", "oslo"],
    "Argentina": ["argentina", "buenos aires"],
    "Colombia": ["colombia", "bogotá", "bogota"],
    "South Africa": ["south africa", "cape town", "johannesburg"],
    "Nigeria": ["nigeria", "lagos"],
    "Kenya": ["kenya", "nairobi"],
}
_ALPHA3 = {"IND": "India", "USA": "United States", "GBR": "United Kingdom", "CAN": "Canada", "DEU": "Germany",
           "FRA": "France", "IRL": "Ireland", "NLD": "Netherlands", "CHE": "Switzerland", "ESP": "Spain",
           "POL": "Poland", "SWE": "Sweden", "ISR": "Israel", "SGP": "Singapore", "JPN": "Japan",
           "KOR": "South Korea", "CHN": "China", "AUS": "Australia", "BRA": "Brazil", "MEX": "Mexico",
           "ARE": "UAE", "TWN": "Taiwan", "ROU": "Romania", "ITA": "Italy", "PRT": "Portugal",
           "CAN": "Canada", "LUX": "Luxembourg", "ARM": "Armenia", "VNM": "Vietnam", "PHL": "Philippines",
           "CRI": "Costa Rica", "SVK": "Slovakia", "CZE": "Czech Republic", "ZAF": "South Africa", "EGY": "Egypt"}
_ALPHA2 = {"IN": "India", "US": "United States", "GB": "United Kingdom", "UK": "United Kingdom", "CA": "Canada",
           "DE": "Germany", "FR": "France", "IE": "Ireland", "NL": "Netherlands", "CH": "Switzerland",
           "ES": "Spain", "PL": "Poland", "SE": "Sweden", "IL": "Israel", "SG": "Singapore", "JP": "Japan",
           "KR": "South Korea", "CN": "China", "AU": "Australia", "BR": "Brazil", "MX": "Mexico", "AE": "UAE"}

_PATTERNS = [
    (country, re.compile(r"(?<![\w])(?:" + "|".join(re.escape(t) for t in sorted(toks, key=len, reverse=True)) + r")(?![\w])", re.I))
    for country, toks in _TOKENS.items()
]
_US_UPPER = re.compile(r"(?<![\w])(?:US|U\.S\.|USA)(?![\w])")


def country_code_to_name(code: str) -> str:
    code = (code or "").strip().upper()
    return _ALPHA3.get(code) or _ALPHA2.get(code) or ""


def resolve_country(location: str) -> str:
    """Best-effort country for a single location string; '' if unknown."""
    if not location:
        return ""
    loc = location.strip()
    # explicit trailing 'XX, India' style: prefer the right-most token match
    best: tuple[int, str] | None = None
    for country, pat in _PATTERNS:
        for m in pat.finditer(loc):
            if best is None or m.start() >= best[0]:
                best = (m.start(), country)
    if best:
        # 'IN' as a US state (Indiana) must not map to India; handled since we match names only.
        return best[1]
    tail = re.search(r"(?:^|[,\s])([A-Z]{3})\s*$", loc)
    if tail and tail.group(1) in _ALPHA3:
        return _ALPHA3[tail.group(1)]
    if _US_UPPER.search(loc) or _US_STATE_RE.search(loc):
        return "United States"
    return ""


def split_locations(raw: str) -> list[str]:
    parts = re.split(r"\s*[;|]\s*|\s{2,}", raw or "")
    return [p.strip() for p in parts if p and p.strip()]


def is_remote_text(text: str) -> bool:
    return bool(re.search(r"\b(remote|work from home|wfh|anywhere)\b", text or "", re.I))
