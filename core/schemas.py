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
- A scheme's rules are `criteria` (all must pass) plus optional
  `alternatives` (at least one group must pass entirely). That covers rules
  like "income <= 2.5L for Category-1, <= 1L for other categories".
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
    """Central government categories. Derived from KarnatakaCategory when not given."""

    GENERAL = "general"
    EWS = "ews"
    OBC = "obc"
    SC = "sc"
    ST = "st"


class KarnatakaCategory(str, Enum):
    """Karnataka's reservation categories: the main category field."""

    GENERAL = "general"
    CAT_1 = "cat_1"
    CAT_2A = "cat_2a"
    CAT_2B = "cat_2b"
    CAT_3A = "cat_3a"
    CAT_3B = "cat_3b"
    SC = "sc"
    ST = "st"


OBC_CATEGORIES = [
    KarnatakaCategory.CAT_1,
    KarnatakaCategory.CAT_2A,
    KarnatakaCategory.CAT_2B,
    KarnatakaCategory.CAT_3A,
    KarnatakaCategory.CAT_3B,
]

_CENTRAL_FROM_KARNATAKA = {
    KarnatakaCategory.GENERAL: SocialCategory.GENERAL,
    KarnatakaCategory.SC: SocialCategory.SC,
    KarnatakaCategory.ST: SocialCategory.ST,
    **{c: SocialCategory.OBC for c in OBC_CATEGORIES},
}


class Religion(str, Enum):
    HINDU = "hindu"
    MUSLIM = "muslim"
    CHRISTIAN = "christian"
    SIKH = "sikh"
    BUDDHIST = "buddhist"
    JAIN = "jain"
    PARSI = "parsi"
    OTHER = "other"


MINORITY_RELIGIONS = [
    Religion.MUSLIM,
    Religion.CHRISTIAN,
    Religion.SIKH,
    Religion.BUDDHIST,
    Religion.JAIN,
    Religion.PARSI,
]


class Community(str, Enum):
    """Specific communities that have their own development-board schemes."""

    ARYA_VYSYA = "arya_vysya"
    BRAHMIN = "brahmin"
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
    GENERAL = "general"  # arts, science, commerce, school education
    ENGINEERING = "engineering"
    MEDICAL = "medical"  # MBBS, BDS, nursing, paramedical
    AYUSH = "ayush"
    AGRICULTURE = "agriculture"
    LAW = "law"
    MBA_MCA = "mba_mca"
    OTHER_PROFESSIONAL = "other_professional"


PROFESSIONAL_STREAMS = [
    CourseStream.ENGINEERING,
    CourseStream.MEDICAL,
    CourseStream.AYUSH,
    CourseStream.AGRICULTURE,
    CourseStream.LAW,
    CourseStream.MBA_MCA,
    CourseStream.OTHER_PROFESSIONAL,
]


class InstitutionType(str, Enum):
    GOVERNMENT = "government"
    AIDED = "aided"
    PRIVATE_UNAIDED = "private_unaided"


class AdmissionQuota(str, Enum):
    """How the student got their seat (post-matric)."""

    GOVERNMENT = "government"  # merit / CET / KEA government seat
    MANAGEMENT = "management"
    COMEDK = "comedk"
    NRI = "nri"


class Residence(str, Enum):
    HOSTELLER = "hosteller"
    DAY_SCHOLAR = "day_scholar"


class ApplicationType(str, Enum):
    FRESH = "fresh"
    RENEWAL = "renewal"


class ParentOccupation(str, Enum):
    FARMER = "farmer"
    AGRICULTURAL_LABOURER = "agricultural_labourer"
    REGISTERED_CONSTRUCTION_WORKER = "registered_construction_worker"
    WEAVER = "weaver"
    FISHERMAN = "fisherman"
    TAXI_DRIVER = "taxi_driver"
    UNCLEAN_OCCUPATION = "unclean_occupation"  # manual scavenging, waste collection, tanning, flaying
    DEFENCE = "defence"  # serving or ex-servicemen
    OTHER = "other"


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

    # who
    state_of_domicile: str | None = Field(default=None, description="State of permanent residence")
    district: str | None = None
    age: int | None = Field(default=None, ge=0, le=120)
    gender: Gender | None = None
    karnataka_category: KarnatakaCategory | None = Field(default=None, description="Karnataka caste category")
    social_category: SocialCategory | None = Field(default=None, description="Central category; derived if not given")
    is_nt_snt: bool | None = Field(default=None, description="Belongs to a nomadic / semi-nomadic tribe")
    religion: Religion | None = None
    community: Community | None = None
    annual_family_income: IncomeRange | None = None
    parent_occupation: ParentOccupation | None = None

    # studies
    education_level: EducationLevel | None = None
    course_stream: CourseStream | None = None
    institution_type: InstitutionType | None = None
    admission_quota: AdmissionQuota | None = None
    is_evening_or_distance_course: bool | None = Field(default=None, description="Evening college or KSOU/distance")
    residence: Residence | None = None
    in_government_hostel: bool | None = Field(
        default=None, description="Has a seat in a government SC/ST/OBC/Minority welfare hostel"
    )
    application_type: ApplicationType | None = None
    marks_percentage: float | None = Field(default=None, ge=0, le=100, description="Marks in the last exam")
    passed_previous_year: bool | None = Field(
        default=None, description="Passed all subjects last year and promoted to the present year"
    )
    is_year_repeater: bool | None = Field(default=None, description="Detained, discontinued or repeating a year")

    # other
    has_disability: bool | None = None
    disability_percentage: int | None = Field(default=None, ge=0, le=100)
    receives_other_scholarship: bool | None = None

    @field_validator("for_whom")
    @classmethod
    def _check_for_whom(cls, v: str | None) -> str | None:
        if v is not None and v not in ("self", "other"):
            raise ValueError('for_whom must be "self" or "other"')
        return v

    @field_validator("state_of_domicile", "district")
    @classmethod
    def _normalize_place(cls, v: str | None) -> str | None:
        return v.strip().lower() if v else v

    @model_validator(mode="after")
    def _derive(self) -> Profile:
        if self.social_category is None and self.karnataka_category is not None:
            self.social_category = _CENTRAL_FROM_KARNATAKA[self.karnataka_category]
        if self.has_disability is None and self.disability_percentage is not None:
            self.has_disability = self.disability_percentage > 0
        return self

    def known_fields(self) -> set[str]:
        return {name for name, value in self if value is not None}

    def missing(self, fields: set[str]) -> set[str]:
        return {f for f in fields if getattr(self, f) is None}

    def merged(self, update: Profile) -> Profile:
        """New profile with every known field of `update` applied on top."""
        data = self.model_dump(exclude_none=True)
        data.update(update.model_dump(exclude_none=True))
        if update.karnataka_category is not None and update.social_category is None:
            data.pop("social_category", None)  # re-derive from the new category
        return Profile.model_validate(data)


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
        self._check_enum_values()
        return self

    def _check_enum_values(self) -> None:
        """Reject values an enum field can never take (catches extraction typos)."""
        annotation = Profile.model_fields[self.field].annotation
        enum_cls = next((a for a in getattr(annotation, "__args__", ()) if isinstance(a, type) and issubclass(a, Enum)), None)
        if enum_cls is None or self.op in (Op.IS_TRUE, Op.IS_FALSE):
            return
        allowed = {m.value for m in enum_cls}
        values = self.value if isinstance(self.value, list) else [self.value]
        bad = [v for v in values if (v.value if isinstance(v, Enum) else v) not in allowed]
        if bad:
            raise ValueError(f"{self.field} cannot be {bad}; allowed: {sorted(allowed)}")


def _is_number(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


class FuzzyCriterion(BaseModel):
    """A rule that can't be reduced to a field check. Shown to the user as a
    condition to confirm; an LLM marks it failed only on clear evidence."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=1)
    description_kn: str | None = None
    source_text: str = Field(min_length=1)
    # A membership condition (e.g. "child of HIV-affected parents") that no
    # profile field can check. Until it is confirmed the verdict stays
    # needs_info, never eligible.
    blocking: bool = False


class SourceRow(BaseModel):
    """One row of the official eligibility table, in both languages."""

    name_en: str
    description_en: str
    name_kn: str | None = None
    description_kn: str | None = None


class SchemeLevel(str, Enum):
    CENTRAL = "central"
    STATE = "state"


class SchemeCategory(str, Enum):
    SCHOLARSHIP = "scholarship"


class StudyLevel(str, Enum):
    PRE_MATRIC = "pre_matric"
    POST_MATRIC = "post_matric"


class Scheme(BaseModel):
    """One scheme, extracted from official pages."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    name: str = Field(min_length=1)
    name_kn: str | None = Field(default=None, description="Name in Kannada")
    description_kn: str | None = None
    level: SchemeLevel
    study_level: StudyLevel | None = None
    department: str = Field(min_length=1)
    department_kn: str | None = None
    states: list[str] = Field(min_length=1, description='"all" for central schemes')
    category: SchemeCategory = SchemeCategory.SCHOLARSHIP
    summary: str = Field(min_length=1)
    summary_kn: str | None = None
    benefit: str = Field(min_length=1)
    benefit_kn: str | None = None
    benefit_amount_max_inr: int | None = Field(default=None, ge=0)

    criteria: list[Criterion] = Field(default_factory=list)
    alternatives: list[list[Criterion]] = Field(
        default_factory=list, description="At least one group must pass entirely (empty = no alternatives)"
    )
    fuzzy_criteria: list[FuzzyCriterion] = Field(default_factory=list)
    documents: list[str] = Field(default_factory=list, description="Document codes, see core/documents.py")
    source_rows: list[SourceRow] = Field(default_factory=list)

    apply_url: str
    source_urls: list[str] = Field(min_length=1)
    ssp_scheme_id: str | None = None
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

    @field_validator("alternatives")
    @classmethod
    def _no_empty_groups(cls, v: list[list[Criterion]]) -> list[list[Criterion]]:
        if any(not group for group in v):
            raise ValueError("alternative groups must not be empty")
        return v

    def all_criteria(self) -> list[Criterion]:
        return [*self.criteria, *(c for group in self.alternatives for c in group)]

    def fields_used(self) -> set[str]:
        return {c.field for c in self.all_criteria()}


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


def _group_status(results: list[CriterionResult]) -> CriterionStatus:
    statuses = {r.status for r in results}
    if CriterionStatus.FAIL in statuses:
        return CriterionStatus.FAIL
    if CriterionStatus.UNKNOWN in statuses:
        return CriterionStatus.UNKNOWN
    return CriterionStatus.PASS


class SchemeVerdict(BaseModel):
    scheme_id: str
    status: EligibilityStatus
    results: list[CriterionResult] = Field(default_factory=list)
    alternative_results: list[list[CriterionResult]] = Field(default_factory=list)
    fuzzy_results: list[FuzzyResult] = Field(default_factory=list)

    @property
    def missing_fields(self) -> set[str]:
        """Fields that, if answered, could change the verdict."""
        if self.status == EligibilityStatus.NOT_ELIGIBLE:
            return set()
        missing = {r.criterion.field for r in self.results if r.status == CriterionStatus.UNKNOWN}
        for group in self.alternative_results:
            if _group_status(group) == CriterionStatus.UNKNOWN:
                missing |= {r.criterion.field for r in group if r.status == CriterionStatus.UNKNOWN}
        return missing

    @property
    def conditions_to_confirm(self) -> list[FuzzyCriterion]:
        return [r.criterion for r in self.fuzzy_results if r.status != CriterionStatus.FAIL]

    @classmethod
    def from_results(
        cls,
        scheme_id: str,
        results: list[CriterionResult],
        fuzzy_results: list[FuzzyResult] | None = None,
        alternative_results: list[list[CriterionResult]] | None = None,
    ) -> SchemeVerdict:
        """Combine rule results into one verdict. We never guess "eligible":

        - any failed required rule, or every alternative group failed,
          or a fuzzy rule clearly failed      -> not_eligible
        - otherwise anything unknown, or a blocking
          condition not yet confirmed         -> needs_info
        - otherwise                           -> eligible (fuzzy rules not
          clearly failed are listed as conditions to confirm)
        """
        fuzzy_results = fuzzy_results or []
        alternative_results = alternative_results or []

        parts = [_group_status(results)]
        if alternative_results:
            alt = {_group_status(g) for g in alternative_results}
            if CriterionStatus.PASS in alt:
                parts.append(CriterionStatus.PASS)
            elif CriterionStatus.UNKNOWN in alt:
                parts.append(CriterionStatus.UNKNOWN)
            else:
                parts.append(CriterionStatus.FAIL)
        if any(r.status == CriterionStatus.FAIL for r in fuzzy_results):
            parts.append(CriterionStatus.FAIL)
        if any(r.criterion.blocking and r.status == CriterionStatus.UNKNOWN for r in fuzzy_results):
            parts.append(CriterionStatus.UNKNOWN)

        if CriterionStatus.FAIL in parts:
            status = EligibilityStatus.NOT_ELIGIBLE
        elif CriterionStatus.UNKNOWN in parts:
            status = EligibilityStatus.NEEDS_INFO
        else:
            status = EligibilityStatus.ELIGIBLE
        return cls(
            scheme_id=scheme_id,
            status=status,
            results=results,
            alternative_results=alternative_results,
            fuzzy_results=fuzzy_results,
        )
