"""Karnataka State Scholarship Portal (SSP) ingestion.

The SSP homepage (ssp.karnataka.gov.in) lists every active scheme, grouped by
department, as <li class='scheme-li' data-scheme-id=.. data-metric-type=..>.
The page's own "View eligibility" popup loads a JSON eligibility table from
SchemeEligibility.ashx, in English (en-US) and Kannada (kn-IN).

    python -m ingest.ssp          # fetch list + eligibility into data/raw/ssp/
"""

from __future__ import annotations

import html
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from ingest.fetch import PoliteFetcher, save_raw

SSP_HOME = "https://ssp.karnataka.gov.in/"
SSP_ELIGIBILITY = "https://ssp.karnataka.gov.in/SchemeEligibility.ashx"
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "ssp"

# data-metric-type on the homepage: 1 = pre-matric (class 1-10), 2 = post-matric (class 11+)
METRIC_TYPES = {"1": "pre_matric", "2": "post_matric"}


@dataclass
class SSPScheme:
    scheme_id: str
    metric_type: str  # "1" or "2"
    level: str  # pre_matric | post_matric
    name: str
    department: str


_ACC_ITEM = re.compile(
    r"<button[^>]*class='ssp-acc-btn[^']*'[^>]*>\s*<span>(?P<dept>.*?)</span>.*?</button>\s*"
    r"<div[^>]*class='ssp-acc-body[^']*'[^>]*>(?P<body>.*?)</div>",
    re.S,
)
_SCHEME_LI = re.compile(
    r"<li class='scheme-li' data-scheme-id='(?P<id>\d+)' data-metric-type='(?P<mt>\d+)'[^>]*>(?P<inner>.*?)</li>",
    re.S,
)


def _clean(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def parse_scheme_list(homepage_html: str) -> list[SSPScheme]:
    schemes: dict[tuple[str, str], SSPScheme] = {}
    for item in _ACC_ITEM.finditer(homepage_html):
        dept = _clean(item.group("dept"))
        for li in _SCHEME_LI.finditer(item.group("body")):
            key = (li.group("id"), li.group("mt"))
            if key in schemes:
                continue
            schemes[key] = SSPScheme(
                scheme_id=li.group("id"),
                metric_type=li.group("mt"),
                level=METRIC_TYPES.get(li.group("mt"), "unknown"),
                name=_clean(li.group("inner")),
                department=dept,
            )
    return list(schemes.values())


_LD_PANEL = re.compile(
    r"<div\s+class=\"pp-panel[^\"]*\"\s+id=\"ld-(?P<which>post|pre)\"[^>]*>(?P<body>.*?)(?=<div\s+class=\"pp-panel|\Z)", re.S
)
_LD_CARD = re.compile(
    r"<h3 class='ld-card-main-title'[^>]*>(?P<dept>.*?)</h3>.*?(?P<d>\d{2})/(?P<m>\d{2})/(?P<y>\d{4})", re.S
)


def parse_deadlines(homepage_html: str) -> dict[tuple[str, str], str]:
    """{(study_level, department): 'YYYY-MM-DD'} from the Last Dates section."""
    out: dict[tuple[str, str], str] = {}
    for panel in _LD_PANEL.finditer(homepage_html):
        level = "post_matric" if panel.group("which") == "post" else "pre_matric"
        for card in _LD_CARD.finditer(panel.group("body")):
            out[(level, _clean(card.group("dept")))] = f"{card.group('y')}-{card.group('m')}-{card.group('d')}"
    return out


def parse_kannada_list(schemes_page_html: str) -> dict[tuple[str, str], tuple[str, str]]:
    """From Schemes.aspx (served in Kannada): {(scheme_id, metric_type):
    (kannada_description, kannada_department)}."""
    out: dict[tuple[str, str], tuple[str, str]] = {}
    for item in _ACC_ITEM.finditer(schemes_page_html):
        dept_kn = _clean(item.group("dept"))
        for li in _SCHEME_LI.finditer(item.group("body")):
            out.setdefault((li.group("id"), li.group("mt")), (_clean(li.group("inner")), dept_kn))
    return out


def eligibility_path(scheme: SSPScheme, lang: str) -> Path:
    return RAW_DIR / "eligibility" / f"{scheme.metric_type}-{scheme.scheme_id}.{lang}.json"


def fetch_all(fetcher: PoliteFetcher | None = None, langs: tuple[str, ...] = ("en-US", "kn-IN")) -> list[SSPScheme]:
    fetcher = fetcher or PoliteFetcher(min_interval=1.0)
    home = fetcher.get(SSP_HOME)
    save_raw(home, RAW_DIR / "homepage.html")
    schemes = parse_scheme_list(home.text)
    (RAW_DIR / "schemes.json").write_text(
        json.dumps([asdict(s) for s in schemes], indent=2, ensure_ascii=False), encoding="utf-8"
    )
    for i, s in enumerate(schemes, 1):
        for lang in langs:
            path = eligibility_path(s, lang)
            if path.exists():
                continue
            got = fetcher.get(SSP_ELIGIBILITY, {"scheme_id": s.scheme_id, "lang": lang, "MetricType": s.metric_type})
            save_raw(got, path)
        print(f"[{i}/{len(schemes)}] {s.level:11} {s.scheme_id:>3} {s.name}", file=sys.stderr)
    return schemes


def load_eligibility(scheme: SSPScheme, lang: str = "en-US") -> list[dict]:
    path = eligibility_path(scheme, lang)
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("eligibility", [])
    except json.JSONDecodeError:
        return []


def load_scheme_list() -> list[SSPScheme]:
    return [SSPScheme(**d) for d in json.loads((RAW_DIR / "schemes.json").read_text(encoding="utf-8"))]


if __name__ == "__main__":
    found = fetch_all()
    print(f"{len(found)} schemes saved under {RAW_DIR}", file=sys.stderr)
