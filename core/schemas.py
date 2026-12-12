"""Core data models: who the user is (Profile), what a scheme requires (Scheme,
Criterion) and what the system concluded (SchemeVerdict).

Design rules:
- Every Profile field is optional. None means "we don't know yet", which is
  what the clarifier agent asks about. It never means "no".
- Income is a range, not an exact number: users pick a bracket, and the rule
  checker can still decide most income rules from a bracket.
- Every Criterion carries the quoted source text it came from, so any verdict
  can show the user the exact rule.
- Scheme data must come from official government domains only.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# --------------------------------------------------------------------------
# Official sources
# --------------------------------------------------------------------------

OFFICIAL_DOMAIN_SUFFIXES: tuple[str, ...] = ("gov.in", "nic.in")


def is_official_url(url: str) -> bool:
    """True if the URL is on a government domain (*.gov.in or *.nic.in)."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    return any(host == s or host.endswith("." + s) for s in OFFICIAL_DOMAIN_SUFFIXES)


# --------------------------------------------------------------------------
# Profile vocabulary
# --------------------------------------------------------------------------


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    TRANSGENDER = "transgender"


class SocialCategory(str, Enum):
    """Central government categories."""

    GENERAL = "general"
    EWS = "ews"
    OBC = "obc"
    SC = "sc"
    ST = "st"


class KarnatakaCategory(str, Enum):
    """Karnataka's state reservation categories, used by state schemes."""

    GENERAL = "general"
    CAT_1 = "cat_1"
    CAT_2A = "cat_2a"
    CAT_2B = "cat_2b"
    CAT_3A = "cat_3a"
    CAT_3B = "cat_3b"
    SC = "sc"
    ST = "st"


class Religion(str, Enum):
    HINDU = "hindu"
    MUSLIM = "muslim"
    CHRISTIAN = "christian"
    SIKH = "sikh"
    BUDDHIST = "buddhist"
    JAIN = "jain"
    PARSI = "parsi"
    OTHER = "other"


class EducationLevel(str, Enum):
    """Level of the course the student is enrolled in now."""

    CLASS_1 = "class_1"
    CLASS_2 = "class_2"
    CLASS_3 = "class_3"
    CLASS_4 = "class_4"
    CLASS_5 = "class_5"
    CLASS_6 = "class_6"
    CLASS_7 = "class_7"
    CLASS_8 = "class_8"
    CLASS_9 = "class_9"
    CLASS_10 = "class_10"
    PUC_1 = "puc_1"  # Karnataka pre-university, equivalent to class 11
    PUC_2 = "puc_2"  # equivalent to class 12
    ITI = "iti"
    DIPLOMA = "diploma"
    UG = "ug"
    PG = "pg"
    PHD = "phd"


PRE_MATRIC_LEVELS = [EducationLevel(f"class_{n}") for n in range(1, 11)]
POST_MATRIC_LEVELS = [
    EducationLevel.PUC_1,
    EducationLevel.PUC_2,
    EducationLevel.ITI,
    EducationLevel.DIPLOMA,
    EducationLevel.UG,
    EducationLevel.PG,
    EducationLevel.PHD,
]


class CourseStream(str, Enum):
    ARTS = "arts"
    SCIENCE = "science"
    COMMERCE = "commerce"
    ENGINEERING = "engineering"
    MEDICAL = "medical"
    LAW = "law"
    OTHER = "other"


class InstitutionType(str, Enum):
    GOVERNMENT = "government"
    AIDED = "aided"
    PRIVATE_UNAIDED = "private_unaided"


class Residence(str, Enum):
    HOSTELLER = "hosteller"
    DAY_SCHOLAR = "day_scholar"


class IncomeRange(BaseModel):
    """Annual family income in INR. high=None means "and above"."""

    model_config = ConfigDict(frozen=True)

    low: int = Field(ge=0)
    high: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _check_order(self) -> IncomeRange:
        if self.high is not None and self.high < self.low:
            raise ValueError("high must be >= low")
        return self

    @classmethod
    def exact(cls, amount: int) -> IncomeRange:
        return cls(low=amount, high=amount)


# --------------------------------------------------------------------------
# Profile
# --------------------------------------------------------------------------


class Profile(BaseModel):
    """Facts about the applicant. No names and no ID numbers, ever."""

    model_config = ConfigDict(extra="forbid")

    for_whom: str | None = Field(default=None, description='"self" or "other" (a helper typing for someone)')

    state_of_domicile: str | None = None
    district: str | None = None
    age: int | None = Field(default=None, ge=0, le=120)
    gender: Gender | None = None
    social_category: SocialCategory | None = None
    karnataka_category: KarnatakaCategory | None = None
    religion: Religion | None = None
    annual_family_income: IncomeRange | None = None

    education_level: EducationLevel | None = None
    course_stream: CourseStream | None = None
    institution_type: InstitutionType | None = None
    residence: Residence | None = None
    marks_percentage: float | None = Field(default=None, ge=0, le=100, description="Marks in the last qualifying exam")

    has_disability: bool | None = None
    disability_percentage: int | None = Field(default=None, ge=0, le=100)
    parent_is_farmer: bool | None = None
    parent_is_registered_construction_worker: bool | None = None
    receives_other_scholarship: bool | None = None

    @field_validator("for_whom")
    @classmethod
    def _check_for_whom(cls, v: str | None) -> str | None:
        if v is not None and v not in ("self", "other"):
            raise ValueError('for_whom must be "self" or "other"')
        return v

    @field_validator("state_of_domicile")
    @classmethod
    def _normalize_state(cls, v: str | None) -> str | None:
        return v.strip().lower() if v else v

    def known_fields(self) -> set[str]:
        return {name for name, value in self if value is not None}

    def missing(self, fields: set[str]) -> set[str]:
        return {f for f in fields if getattr(self, f) is None}


PROFILE_FIELDS: frozenset[str] = frozenset(Profile.model_fields)

# Fields that hold ranges and are compared with range-aware logic.
RANGE_FIELDS: frozenset[str] = frozenset({"annual_family_income"})


# --------------------------------------------------------------------------
# Scheme rules
# --------------------------------------------------------------------------


class Op(str, Enum):
    EQ = "eq"
    NE = "ne"
    IN = "in"
    NOT_IN = "not_in"
    LT = "lt"
    LTE = "lte"
    GT = "gt"
    GTE = "gte"
    BETWEEN = "between"  # inclusive, value = [low, high]
    IS_TRUE = "is_true"
    IS_FALSE = "is_false"


NUMERIC_OPS = {Op.LT, Op.LTE, Op.GT, Op.GTE}


class Criterion(BaseModel):
    """One checkable eligibility rule, e.g. annual_family_income lte 250000."""

    model_config = ConfigDict(extra="forbid")

    field: str
    op: Op
    value: Any = None
    source_text: str = Field(min_length=1, description="The rule quoted from the official source")

    @field_validator("field")
    @classmethod
    def _known_field(cls, v: str) -> str:
        if v not in PROFILE_FIELDS:
            raise ValueError(f"unknown profile field: {v!r}")
        return v

    @model_validator(mode="after")
    def _value_matches_op(self) -> Criterion:
        op, value = self.op, self.value
        if op in (Op.IS_TRUE, Op.IS_FALSE):
            if value is not None:
                raise ValueError(f"{op.value} takes no value")
        elif op in (Op.IN, Op.NOT_IN):
            if not isinstance(value, list) or not value:
                raise ValueError(f"{op.value} needs a non-empty list")
        elif op == Op.BETWEEN:
            if not (isinstance(value, list) and len(value) == 2 and all(_is_number(x) for x in value)):
                raise ValueError("between needs [low, high] numbers")
            if value[0] > value[1]:
                raise ValueError("between needs low <= high")
        elif op in NUMERIC_OPS:
            if not _is_number(value):
                raise ValueError(f"{op.value} needs a number")
        elif value is None:
            raise ValueError(f"{op.value} needs a value")
        if self.field in RANGE_FIELDS and op not in NUMERIC_OPS | {Op.BETWEEN}:
            raise ValueError(f"{self.field} only supports numeric comparisons")
        return self


def _is_number(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


class FuzzyCriterion(BaseModel):
    """A rule that can't be reduced to a field check; an LLM judges it."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=1)
    source_text: str = Field(min_length=1)


class SchemeLevel(str, Enum):
    CENTRAL = "central"
    STATE = "state"


class SchemeCategory(str, Enum):
    SCHOLARSHIP = "scholarship"


class Scheme(BaseModel):
    """One scheme, extracted from official pages and checked by a human."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    name: str = Field(min_length=1)
    name_kn: str | None = Field(default=None, description="Name in Kannada")
    level: SchemeLevel
    administering_body: str = Field(min_length=1)
    states: list[str] = Field(min_length=1, description='"all" for central schemes')
    category: SchemeCategory = SchemeCategory.SCHOLARSHIP
    summary: str = Field(min_length=1)
    benefit: str = Field(min_length=1)
    benefit_amount_max_inr: int | None = Field(default=None, ge=0)

    criteria: list[Criterion] = Field(default_factory=list)
    fuzzy_criteria: list[FuzzyCriterion] = Field(default_factory=list)
    documents: list[str] = Field(default_factory=list)

    apply_url: str
    source_urls: list[str] = Field(min_length=1)
    academic_year: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}$")
    deadline: date | None = None
    last_verified: date
    verified_by_human: bool = False

    @field_validator("states")
    @classmethod
    def _normalize_states(cls, v: list[str]) -> list[str]:
        return [s.strip().lower() for s in v]

    @field_validator("apply_url")
    @classmethod
    def _official_apply_url(cls, v: str) -> str:
        if not is_official_url(v):
            raise ValueError(f"apply_url is not an official government URL: {v}")
        return v

    @field_validator("source_urls")
    @classmethod
    def _official_sources(cls, v: list[str]) -> list[str]:
        bad = [u for u in v if not is_official_url(u)]
        if bad:
            raise ValueError(f"source URLs must be official government URLs: {bad}")
        return v

    def fields_used(self) -> set[str]:
        return {c.field for c in self.criteria}


# --------------------------------------------------------------------------
# Verdicts
# --------------------------------------------------------------------------


class CriterionStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"


class CriterionResult(BaseModel):
    criterion: Criterion
    status: CriterionStatus
    user_value: Any = None
    note: str = ""


class FuzzyResult(BaseModel):
    criterion: FuzzyCriterion
    status: CriterionStatus
    reasoning: str = ""


class EligibilityStatus(str, Enum):
    ELIGIBLE = "eligible"
    NOT_ELIGIBLE = "not_eligible"
    NEEDS_INFO = "needs_info"


class SchemeVerdict(BaseModel):
    scheme_id: str
    status: EligibilityStatus
    results: list[CriterionResult] = Field(default_factory=list)
    fuzzy_results: list[FuzzyResult] = Field(default_factory=list)

    @property
    def missing_fields(self) -> set[str]:
        return {r.criterion.field for r in self.results if r.status == CriterionStatus.UNKNOWN}

    @classmethod
    def from_results(
        cls,
        scheme_id: str,
        results: list[CriterionResult],
        fuzzy_results: list[FuzzyResult] | None = None,
    ) -> SchemeVerdict:
        """Any failed rule means not eligible; otherwise any unknown means we
        need more info; only all-pass is eligible. We never guess "eligible"."""
        fuzzy_results = fuzzy_results or []
        statuses = [r.status for r in results] + [r.status for r in fuzzy_results]
        if CriterionStatus.FAIL in statuses:
            status = EligibilityStatus.NOT_ELIGIBLE
        elif CriterionStatus.UNKNOWN in statuses:
            status = EligibilityStatus.NEEDS_INFO
        else:
            status = EligibilityStatus.ELIGIBLE
        return cls(scheme_id=scheme_id, status=status, results=results, fuzzy_results=fuzzy_results)
