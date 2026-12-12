"""Loads the scheme files and groups them for the searcher agents."""

from __future__ import annotations

import difflib
import re
from functools import lru_cache
from pathlib import Path

from core.schemas import Scheme

SCHEMES_DIR = Path(__file__).resolve().parent.parent / "data" / "schemes"

# Each searcher agent covers one group of departments.
SEARCH_GROUPS: dict[str, dict] = {
    "caste_welfare": {
        "label": "Caste & community welfare",
        "label_kn": "ಜಾತಿ ಮತ್ತು ಸಮುದಾಯ ಕಲ್ಯಾಣ",
        "departments": [
            "Social Welfare Department",
            "Tribal Welfare Department",
            "Backward Classes Welfare Department",
            "Department of Minority welfare",
            "Karnataka Arya Vysya Community Development Corporation",
            "Karnataka State Brahmin Development Board",
        ],
    },
    "professional": {
        "label": "Professional courses",
        "label_kn": "ವೃತ್ತಿಪರ ಕೋರ್ಸ್‌ಗಳು",
        "departments": ["Department of Technical Education", "Department of Medical Education", "AYUSH"],
    },
    "merit_girls": {
        "label": "Merit & girl students",
        "label_kn": "ಪ್ರತಿಭೆ ಮತ್ತು ವಿದ್ಯಾರ್ಥಿನಿಯರು",
        "departments": ["Department of Collegiate Education", "Department of School Education and Literacy"],
    },
    "parent_occupation": {
        "label": "Parent's occupation",
        "label_kn": "ಪೋಷಕರ ವೃತ್ತಿ",
        "departments": [
            "Department of Agriculture(KSDA)",
            "Department of Fisheries",
            "Department of Handlooms and Textiles",
            "Transport Department",
            "Karnataka building and other constructions workers",
        ],
    },
    "disability": {
        "label": "Disability",
        "label_kn": "ಅಂಗವೈಕಲ್ಯ",
        "departments": ["Department of Disability Welfare"],
    },
    "schools": {
        "label": "School programmes",
        "label_kn": "ಶಾಲಾ ಕಾರ್ಯಕ್ರಮಗಳು",
        "departments": ["Samagra Shikhana Karnataka", "Sainik School"],
    },
}

_DEPT_TO_GROUP = {d: g for g, info in SEARCH_GROUPS.items() for d in info["departments"]}

# Benefit "focus" tags, matched against scheme text, used by the ranker.
FOCUS_KEYWORDS: dict[str, list[str]] = {
    "fees": ["fee", "tuition", "reimburse", "ಶುಲ್ಕ"],
    "hostel_food": ["hostel", "food", "accommodation", "maintenance", "ವಸತಿ", "ಊಟ"],
    "stipend": ["stipend", "scholarship", "allowance", "ವೇತನ"],
    "merit_award": ["merit", "award", "puraskara", "prize", "cash", "incentive", "ಪುರಸ್ಕಾರ"],
}


def group_of(scheme: Scheme) -> str:
    return _DEPT_TO_GROUP.get(scheme.department, "caste_welfare")


def focus_tags(scheme: Scheme) -> set[str]:
    text = " ".join(filter(None, [scheme.name, scheme.benefit, scheme.summary, scheme.description_kn])).lower()
    return {tag for tag, words in FOCUS_KEYWORDS.items() if any(w in text for w in words)}


class Catalog:
    def __init__(self, schemes: list[Scheme]) -> None:
        self.schemes = sorted(schemes, key=lambda s: s.id)
        self.by_id = {s.id: s for s in self.schemes}

    @classmethod
    def load(cls, directory: Path = SCHEMES_DIR) -> Catalog:
        files = sorted(directory.glob("*.json"))
        return cls([Scheme.model_validate_json(f.read_text(encoding="utf-8")) for f in files])

    def in_group(self, group: str) -> list[Scheme]:
        return [s for s in self.schemes if group_of(s) == group]

    def find_by_name(self, query: str, limit: int = 3) -> list[Scheme]:
        """Fuzzy name lookup for "am I eligible for <scheme>?" questions."""
        q = _simplify(query)
        if not q:
            return []
        scored = []
        for s in self.schemes:
            names = [s.name, s.name_kn or ""]
            best = max(difflib.SequenceMatcher(None, q, _simplify(n)).ratio() for n in names)
            if any(q in _simplify(n) for n in names if n):
                best = max(best, 0.9)
            scored.append((best, s))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [s for score, s in scored[:limit] if score >= 0.45]


def _simplify(text: str) -> str:
    return re.sub(r"[^\w]+", " ", text.lower()).strip()


@lru_cache(maxsize=1)
def default_catalog() -> Catalog:
    return Catalog.load()
