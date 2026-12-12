"""Question bank: how to ask for each profile field, with answer buttons.

The clarifier picks which fields to ask; this module says how. Answers come
back as option values that map straight onto Profile fields, so a button
press never needs the LLM.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from core.schemas import IncomeRange, Profile

YES_NO = [
    {"value": True, "label": "Yes", "label_kn": "ಹೌದು"},
    {"value": False, "label": "No", "label_kn": "ಇಲ್ಲ"},
]

# Bracket edges match the income limits used by SSP schemes, so a bracket
# answer settles every income rule. Values are "low-high" in rupees.
INCOME_OPTIONS = [
    {"value": "0-100000", "label": "Up to ₹1 lakh", "label_kn": "₹1 ಲಕ್ಷದವರೆಗೆ"},
    {"value": "100001-250000", "label": "₹1 – 2.5 lakh", "label_kn": "₹1 – 2.5 ಲಕ್ಷ"},
    {"value": "250001-350000", "label": "₹2.5 – 3.5 lakh", "label_kn": "₹2.5 – 3.5 ಲಕ್ಷ"},
    {"value": "350001-600000", "label": "₹3.5 – 6 lakh", "label_kn": "₹3.5 – 6 ಲಕ್ಷ"},
    {"value": "600001-800000", "label": "₹6 – 8 lakh", "label_kn": "₹6 – 8 ಲಕ್ಷ"},
    {"value": "800001-1000000", "label": "₹8 – 10 lakh", "label_kn": "₹8 – 10 ಲಕ್ಷ"},
    {"value": "1000001-", "label": "Above ₹10 lakh", "label_kn": "₹10 ಲಕ್ಷಕ್ಕಿಂತ ಹೆಚ್ಚು"},
]


class Question(BaseModel):
    field: str
    text: str
    text_kn: str
    kind: str  # "choice" | "number"
    options: list[dict[str, Any]] = []
    min: float | None = None
    max: float | None = None


def _q(field, text, text_kn, options=None, kind="choice", **kw) -> Question:
    return Question(field=field, text=text, text_kn=text_kn, kind=kind, options=options or [], **kw)


QUESTIONS: dict[str, Question] = {
    q.field: q
    for q in [
        _q("education_level", "What is the student studying now?", "ವಿದ್ಯಾರ್ಥಿ ಈಗ ಯಾವ ತರಗತಿ/ಕೋರ್ಸ್ ಓದುತ್ತಿದ್ದಾರೆ?", [
            {"value": "class_1", "label": "Class 1–5", "label_kn": "1–5ನೇ ತರಗತಿ"},
            {"value": "class_6", "label": "Class 6–8", "label_kn": "6–8ನೇ ತರಗತಿ"},
            {"value": "class_9", "label": "Class 9", "label_kn": "9ನೇ ತರಗತಿ"},
            {"value": "class_10", "label": "Class 10", "label_kn": "10ನೇ ತರಗತಿ"},
            {"value": "puc_1", "label": "1st PUC", "label_kn": "ಪ್ರಥಮ ಪಿಯುಸಿ"},
            {"value": "puc_2", "label": "2nd PUC", "label_kn": "ದ್ವಿತೀಯ ಪಿಯುಸಿ"},
            {"value": "iti", "label": "ITI", "label_kn": "ಐಟಿಐ"},
            {"value": "diploma", "label": "Diploma", "label_kn": "ಡಿಪ್ಲೊಮಾ"},
            {"value": "ug", "label": "Degree (UG)", "label_kn": "ಪದವಿ"},
            {"value": "pg", "label": "Post-graduation", "label_kn": "ಸ್ನಾತಕೋತ್ತರ"},
            {"value": "phd", "label": "PhD", "label_kn": "ಪಿಎಚ್‌ಡಿ"},
        ]),
        _q("karnataka_category", "Which category does the family belong to?", "ಕುಟುಂಬ ಯಾವ ಪ್ರವರ್ಗಕ್ಕೆ ಸೇರಿದೆ?", [
            {"value": "sc", "label": "SC", "label_kn": "ಪರಿಶಿಷ್ಟ ಜಾತಿ"},
            {"value": "st", "label": "ST", "label_kn": "ಪರಿಶಿಷ್ಟ ಪಂಗಡ"},
            {"value": "cat_1", "label": "Category 1", "label_kn": "ಪ್ರವರ್ಗ 1"},
            {"value": "cat_2a", "label": "Category 2A", "label_kn": "ಪ್ರವರ್ಗ 2ಎ"},
            {"value": "cat_2b", "label": "Category 2B", "label_kn": "ಪ್ರವರ್ಗ 2ಬಿ"},
            {"value": "cat_3a", "label": "Category 3A", "label_kn": "ಪ್ರವರ್ಗ 3ಎ"},
            {"value": "cat_3b", "label": "Category 3B", "label_kn": "ಪ್ರವರ್ಗ 3ಬಿ"},
            {"value": "general", "label": "General", "label_kn": "ಸಾಮಾನ್ಯ"},
        ]),
        _q("annual_family_income", "What is the family's yearly income?", "ಕುಟುಂಬದ ವಾರ್ಷಿಕ ಆದಾಯ ಎಷ್ಟು?", INCOME_OPTIONS),
        _q("gender", "Is the student a girl or a boy?", "ವಿದ್ಯಾರ್ಥಿ ಹುಡುಗಿಯೇ ಹುಡುಗನೇ?", [
            {"value": "female", "label": "Girl", "label_kn": "ಹುಡುಗಿ"},
            {"value": "male", "label": "Boy", "label_kn": "ಹುಡುಗ"},
            {"value": "transgender", "label": "Transgender", "label_kn": "ಲಿಂಗತ್ವ ಅಲ್ಪಸಂಖ್ಯಾತ"},
        ]),
        _q("religion", "What is the family's religion?", "ಕುಟುಂಬದ ಧರ್ಮ ಯಾವುದು?", [
            {"value": "hindu", "label": "Hindu", "label_kn": "ಹಿಂದೂ"},
            {"value": "muslim", "label": "Muslim", "label_kn": "ಮುಸ್ಲಿಂ"},
            {"value": "christian", "label": "Christian", "label_kn": "ಕ್ರಿಶ್ಚಿಯನ್"},
            {"value": "jain", "label": "Jain", "label_kn": "ಜೈನ"},
            {"value": "buddhist", "label": "Buddhist", "label_kn": "ಬೌದ್ಧ"},
            {"value": "sikh", "label": "Sikh", "label_kn": "ಸಿಖ್"},
            {"value": "parsi", "label": "Parsi", "label_kn": "ಪಾರ್ಸಿ"},
            {"value": "other", "label": "Other", "label_kn": "ಇತರೆ"},
        ]),
        _q("course_stream", "Which type of course?", "ಯಾವ ರೀತಿಯ ಕೋರ್ಸ್?", [
            {"value": "general", "label": "Arts / Science / Commerce", "label_kn": "ಕಲೆ / ವಿಜ್ಞಾನ / ವಾಣಿಜ್ಯ"},
            {"value": "engineering", "label": "Engineering / Technical", "label_kn": "ಎಂಜಿನಿಯರಿಂಗ್ / ತಾಂತ್ರಿಕ"},
            {"value": "medical", "label": "Medical / Nursing / Paramedical", "label_kn": "ವೈದ್ಯಕೀಯ / ನರ್ಸಿಂಗ್"},
            {"value": "ayush", "label": "AYUSH", "label_kn": "ಆಯುಷ್"},
            {"value": "agriculture", "label": "Agriculture", "label_kn": "ಕೃಷಿ"},
            {"value": "law", "label": "Law", "label_kn": "ಕಾನೂನು"},
            {"value": "mba_mca", "label": "MBA / MCA", "label_kn": "ಎಂಬಿಎ / ಎಂಸಿಎ"},
            {"value": "other_professional", "label": "Other professional", "label_kn": "ಇತರೆ ವೃತ್ತಿಪರ"},
        ]),
        _q("institution_type", "What type of school or college?", "ಯಾವ ರೀತಿಯ ಶಾಲೆ/ಕಾಲೇಜು?", [
            {"value": "government", "label": "Government", "label_kn": "ಸರ್ಕಾರಿ"},
            {"value": "aided", "label": "Aided", "label_kn": "ಅನುದಾನಿತ"},
            {"value": "private_unaided", "label": "Private (unaided)", "label_kn": "ಖಾಸಗಿ (ಅನುದಾನರಹಿತ)"},
        ]),
        _q("admission_quota", "How did the student get the seat?", "ಸೀಟು ಹೇಗೆ ಸಿಕ್ಕಿತು?", [
            {"value": "government", "label": "Government / CET / merit seat", "label_kn": "ಸರ್ಕಾರಿ / ಸಿಇಟಿ ಸೀಟು"},
            {"value": "management", "label": "Management quota", "label_kn": "ಆಡಳಿತ ಮಂಡಳಿ ಕೋಟಾ"},
            {"value": "comedk", "label": "COMEDK", "label_kn": "ಕಾಮೆಡ್‌ಕೆ"},
            {"value": "nri", "label": "NRI quota", "label_kn": "ಎನ್‌ಆರ್‌ಐ ಕೋಟಾ"},
        ]),
        _q("residence", "Does the student stay in a hostel?", "ವಿದ್ಯಾರ್ಥಿ ಹಾಸ್ಟೆಲ್‌ನಲ್ಲಿ ಇದ್ದಾರೆಯೇ?", [
            {"value": "hosteller", "label": "Hostel", "label_kn": "ಹಾಸ್ಟೆಲ್"},
            {"value": "day_scholar", "label": "Stays at home", "label_kn": "ಮನೆಯಿಂದ"},
        ]),
        _q("in_government_hostel", "Is it a government SC/ST/OBC/minority welfare hostel?", "ಅದು ಸರ್ಕಾರಿ SC/ST/OBC/ಅಲ್ಪಸಂಖ್ಯಾತ ಕಲ್ಯಾಣ ಹಾಸ್ಟೆಲ್ ಆಗಿದೆಯೇ?", YES_NO),
        _q("marks_percentage", "What percentage did the student get in the last exam?", "ಕಳೆದ ಪರೀಕ್ಷೆಯಲ್ಲಿ ಶೇಕಡ ಎಷ್ಟು ಅಂಕ ಬಂದಿದೆ?", kind="number", min=0, max=100),
        _q("passed_previous_year", "Did the student pass all subjects last year?", "ಕಳೆದ ವರ್ಷ ಎಲ್ಲಾ ವಿಷಯಗಳಲ್ಲಿ ಪಾಸ್ ಆಗಿದ್ದಾರೆಯೇ?", YES_NO),
        _q("is_year_repeater", "Is the student repeating a year?", "ವಿದ್ಯಾರ್ಥಿ ಒಂದು ವರ್ಷವನ್ನು ಪುನರಾವರ್ತಿಸುತ್ತಿದ್ದಾರೆಯೇ?", YES_NO),
        _q("is_evening_or_distance_course", "Is it an evening college or a KSOU / distance course?", "ಸಂಜೆ ಕಾಲೇಜು ಅಥವಾ KSOU/ದೂರಶಿಕ್ಷಣವೇ?", YES_NO),
        _q("application_type", "Is this a new application or a renewal?", "ಇದು ಹೊಸ ಅರ್ಜಿಯೇ ಅಥವಾ ನವೀಕರಣವೇ?", [
            {"value": "fresh", "label": "New (fresh)", "label_kn": "ಹೊಸ ಅರ್ಜಿ"},
            {"value": "renewal", "label": "Renewal", "label_kn": "ನವೀಕರಣ"},
        ]),
        _q("parent_occupation", "What does the parent do for a living?", "ಪೋಷಕರ ವೃತ್ತಿ ಏನು?", [
            {"value": "farmer", "label": "Farmer", "label_kn": "ರೈತ"},
            {"value": "agricultural_labourer", "label": "Farm labourer", "label_kn": "ಕೃಷಿ ಕಾರ್ಮಿಕ"},
            {"value": "registered_construction_worker", "label": "Registered construction worker", "label_kn": "ನೋಂದಾಯಿತ ಕಟ್ಟಡ ಕಾರ್ಮಿಕ"},
            {"value": "weaver", "label": "Weaver", "label_kn": "ನೇಕಾರ"},
            {"value": "fisherman", "label": "Fisherman", "label_kn": "ಮೀನುಗಾರ"},
            {"value": "taxi_driver", "label": "Taxi / auto driver", "label_kn": "ಟ್ಯಾಕ್ಸಿ / ಆಟೋ ಚಾಲಕ"},
            {"value": "defence", "label": "Defence / ex-serviceman", "label_kn": "ರಕ್ಷಣಾ ಸಿಬ್ಬಂದಿ / ಮಾಜಿ ಸೈನಿಕ"},
            {"value": "unclean_occupation", "label": "Sanitation / waste work", "label_kn": "ಸ್ವಚ್ಛತೆ / ತ್ಯಾಜ್ಯ ಕೆಲಸ"},
            {"value": "other", "label": "Something else", "label_kn": "ಇತರೆ"},
        ]),
        _q("has_disability", "Does the student have a disability?", "ವಿದ್ಯಾರ್ಥಿಗೆ ಅಂಗವೈಕಲ್ಯ ಇದೆಯೇ?", YES_NO),
        _q("disability_percentage", "What disability percentage is on the certificate?", "ಪ್ರಮಾಣ ಪತ್ರದಲ್ಲಿ ಅಂಗವೈಕಲ್ಯ ಶೇಕಡ ಎಷ್ಟು?", kind="number", min=0, max=100),
        _q("is_nt_snt", "Does the family belong to a nomadic or semi-nomadic tribe (NT/SNT)?", "ಕುಟುಂಬ ಅಲೆಮಾರಿ/ಅರೆ ಅಲೆಮಾರಿ ಸಮುದಾಯಕ್ಕೆ ಸೇರಿದೆಯೇ?", YES_NO),
        _q("community", "Does the family belong to one of these communities?", "ಕುಟುಂಬ ಈ ಸಮುದಾಯಗಳಲ್ಲಿ ಒಂದಕ್ಕೆ ಸೇರಿದೆಯೇ?", [
            {"value": "arya_vysya", "label": "Arya Vysya", "label_kn": "ಆರ್ಯ ವೈಶ್ಯ"},
            {"value": "brahmin", "label": "Brahmin", "label_kn": "ಬ್ರಾಹ್ಮಣ"},
            {"value": "other", "label": "Neither", "label_kn": "ಯಾವುದೂ ಅಲ್ಲ"},
        ]),
        _q("receives_other_scholarship", "Is the student already getting another scholarship?", "ವಿದ್ಯಾರ್ಥಿ ಈಗಾಗಲೇ ಬೇರೆ ವಿದ್ಯಾರ್ಥಿವೇತನ ಪಡೆಯುತ್ತಿದ್ದಾರೆಯೇ?", YES_NO),
        _q("state_of_domicile", "Is the family from Karnataka?", "ಕುಟುಂಬ ಕರ್ನಾಟಕದವರೇ?", [
            {"value": "karnataka", "label": "Yes, Karnataka", "label_kn": "ಹೌದು, ಕರ್ನಾಟಕ"},
            {"value": "other", "label": "Another state", "label_kn": "ಬೇರೆ ರಾಜ್ಯ"},
        ]),
    ]
}

# Three conditions nearly every student meets, asked as one question first.
STANDARD_CHECK_FIELDS = ["passed_previous_year", "is_year_repeater", "is_evening_or_distance_course"]
QUESTIONS["standard_checks"] = Question(
    field="standard_checks",
    text="Are all of these true? Passed all subjects last year · Not repeating a year · Not in an evening college or KSOU/distance course",
    text_kn="ಇವೆಲ್ಲವೂ ಸರಿಯೇ? ಕಳೆದ ವರ್ಷ ಎಲ್ಲಾ ವಿಷಯಗಳಲ್ಲಿ ಪಾಸ್ · ವರ್ಷ ಪುನರಾವರ್ತಿಸುತ್ತಿಲ್ಲ · ಸಂಜೆ ಕಾಲೇಜು ಅಥವಾ KSOU/ದೂರಶಿಕ್ಷಣ ಅಲ್ಲ",
    kind="choice",
    options=[
        {"value": True, "label": "Yes, all true", "label_kn": "ಹೌದು, ಎಲ್ಲವೂ ಸರಿ"},
        {"value": False, "label": "Not all", "label_kn": "ಎಲ್ಲವೂ ಅಲ್ಲ"},
    ],
)

# Study levels, for questions whose answers depend on where the student is.
SCHOOL_LEVELS = {f"class_{i}" for i in range(1, 11)}
PRE_DEGREE_LEVELS = {"puc_1", "puc_2", "iti", "diploma"}

# PU colleges, ITIs and polytechnics admit on merit or on a paid management
# seat; KCET, COMEDK and NRI quotas only exist for degree courses.
_SEAT_SIMPLE = _q("admission_quota", "Is it a regular seat or a paid management seat?", "ಇದು ಸಾಮಾನ್ಯ ಸೀಟೇ ಅಥವಾ ಹಣ ಪಾವತಿಸಿದ ಆಡಳಿತ ಮಂಡಳಿ ಸೀಟೇ?", [
    {"value": "government", "label": "Regular / merit seat", "label_kn": "ಸಾಮಾನ್ಯ / ಮೆರಿಟ್ ಸೀಟು"},
    {"value": "management", "label": "Management (paid) seat", "label_kn": "ಆಡಳಿತ ಮಂಡಳಿ (ಹಣ ಪಾವತಿ) ಸೀಟು"},
])


def question_for(field: str, profile: Profile) -> Question:
    """The question for a field, worded for where this student studies."""
    if field == "admission_quota":
        level = profile.education_level.value if profile.education_level else None
        stream = profile.course_stream.value if profile.course_stream else None
        if level in PRE_DEGREE_LEVELS or (level in {"ug", "pg"} and stream == "general"):
            return _SEAT_SIMPLE
    return QUESTIONS[field]


# When two fields unlock the same number of schemes, ask in this order.
BASE_PRIORITY = [
    "education_level", "standard_checks", "karnataka_category", "annual_family_income", "gender", "course_stream",
    "religion", "institution_type", "admission_quota", "marks_percentage", "residence",
    "in_government_hostel", "passed_previous_year", "is_year_repeater", "parent_occupation",
    "has_disability", "application_type", "is_evening_or_distance_course", "is_nt_snt",
    "community", "disability_percentage", "receives_other_scholarship", "state_of_domicile",
]


FIELD_LABELS: dict[str, tuple[str, str]] = {
    "for_whom": ("Asking for", "ಯಾರಿಗಾಗಿ"),
    "state_of_domicile": ("State", "ರಾಜ್ಯ"),
    "district": ("District", "ಜಿಲ್ಲೆ"),
    "age": ("Age", "ವಯಸ್ಸು"),
    "gender": ("Gender", "ಲಿಂಗ"),
    "karnataka_category": ("Category", "ಪ್ರವರ್ಗ"),
    "social_category": ("Central category", "ಕೇಂದ್ರ ಪ್ರವರ್ಗ"),
    "is_nt_snt": ("NT/SNT", "ಅಲೆಮಾರಿ/ಅರೆ ಅಲೆಮಾರಿ"),
    "religion": ("Religion", "ಧರ್ಮ"),
    "community": ("Community", "ಸಮುದಾಯ"),
    "annual_family_income": ("Family income", "ಕುಟುಂಬದ ಆದಾಯ"),
    "parent_occupation": ("Parent's work", "ಪೋಷಕರ ವೃತ್ತಿ"),
    "education_level": ("Studying", "ಓದುತ್ತಿರುವುದು"),
    "course_stream": ("Course", "ಕೋರ್ಸ್"),
    "institution_type": ("Institution", "ಸಂಸ್ಥೆ"),
    "admission_quota": ("Seat", "ಸೀಟು"),
    "is_evening_or_distance_course": ("Evening/distance", "ಸಂಜೆ/ದೂರಶಿಕ್ಷಣ"),
    "residence": ("Stays", "ವಾಸ"),
    "in_government_hostel": ("Govt hostel", "ಸರ್ಕಾರಿ ಹಾಸ್ಟೆಲ್"),
    "application_type": ("Application", "ಅರ್ಜಿ"),
    "marks_percentage": ("Last exam %", "ಕಳೆದ ಪರೀಕ್ಷೆ %"),
    "passed_previous_year": ("Passed last year", "ಕಳೆದ ವರ್ಷ ಪಾಸ್"),
    "is_year_repeater": ("Repeating a year", "ವರ್ಷ ಪುನರಾವರ್ತನೆ"),
    "has_disability": ("Disability", "ಅಂಗವೈಕಲ್ಯ"),
    "disability_percentage": ("Disability %", "ಅಂಗವೈಕಲ್ಯ %"),
    "receives_other_scholarship": ("Other scholarship", "ಬೇರೆ ವಿದ್ಯಾರ್ಥಿವೇತನ"),
}


def _value_label(field: str, value: Any, kn: bool, profile: Profile | None = None) -> str:
    if field == "annual_family_income":
        low, high = value["low"], value["high"]
        key = f"{low}-{high if high is not None else ''}"
        for o in INCOME_OPTIONS:
            if o["value"] == key:
                return o["label_kn"] if kn else o["label"]
        fmt = lambda n: f"₹{n / 100000:g} {'ಲಕ್ಷ' if kn else 'lakh'}"  # noqa: E731
        if high is None:
            return f"{'ಮೇಲ್ಪಟ್ಟು' if kn else 'above'} {fmt(low)}"
        return fmt(high) if low == high else f"{fmt(low)} – {fmt(high)}"
    if isinstance(value, bool):
        return ("ಹೌದು" if value else "ಇಲ್ಲ") if kn else ("Yes" if value else "No")
    q = question_for(field, profile) if profile is not None and field in QUESTIONS else QUESTIONS.get(field)
    if q:
        for o in q.options:
            if o["value"] == value:
                return o["label_kn"] if kn else o["label"]
    if field == "for_whom":
        return {"self": ("ನನಗೆ", "Myself"), "other": ("ಬೇರೆಯವರಿಗೆ", "Someone else")}[value][0 if kn else 1]
    return str(value).replace("_", " ").title() if isinstance(value, str) else str(value)


def describe_profile(profile: Profile, language: str = "en") -> list[dict[str, str]]:
    """Known facts as display rows for the "what we know" panel."""
    kn = language == "kn"
    data = profile.model_dump(mode="json", exclude_none=True)
    rows = []
    for field, value in data.items():
        if field == "social_category":
            continue
        label = FIELD_LABELS.get(field, (field, field))[1 if kn else 0]
        rows.append({"field": field, "label": label, "value": _value_label(field, value, kn, profile)})
    return rows


def parse_answer(field: str, value: Any) -> Profile:
    """Turn a button/number answer into a one-field Profile update."""
    if field == "standard_checks":
        if value is True or str(value).lower() == "true":
            return Profile(passed_previous_year=True, is_year_repeater=False, is_evening_or_distance_course=False)
        return Profile()  # "not all": the clarifier will ask each one separately
    if field == "annual_family_income":
        low, _, high = str(value).partition("-")
        return Profile(annual_family_income=IncomeRange(low=int(low), high=int(high) if high else None))
    if field in ("marks_percentage",):
        return Profile(**{field: float(value)})
    if field in ("disability_percentage", "age"):
        return Profile(**{field: int(float(value))})
    return Profile.model_validate({field: value})
