"""Documents and IDs needed to apply on the Karnataka State Scholarship Portal.

Taken from the "Process" section of https://ssp.karnataka.gov.in/ (account
creation and application submission steps). Links are official sites only.
The Kannada text is our translation, not official wording.
"""

from __future__ import annotations

from pydantic import BaseModel


class Document(BaseModel):
    code: str
    name: str
    name_kn: str
    how_to_get: str
    how_to_get_kn: str
    link: str | None = None
    applies_to: str = ""  # short note on who needs it


DOCUMENTS: dict[str, Document] = {
    d.code: d
    for d in [
        Document(
            code="aadhaar",
            name="Student's Aadhaar number",
            name_kn="ವಿದ್ಯಾರ್ಥಿಯ ಆಧಾರ್ ಸಂಖ್ಯೆ",
            how_to_get="Needed to create the SSP account. The name and gender must match Aadhaar.",
            how_to_get_kn="SSP ಖಾತೆ ತೆರೆಯಲು ಬೇಕು. ಹೆಸರು ಮತ್ತು ಲಿಂಗ ಆಧಾರ್‌ನಲ್ಲಿರುವಂತೆಯೇ ಇರಬೇಕು.",
            link="https://uidai.gov.in/",
            applies_to="Everyone",
        ),
        Document(
            code="aadhaar_seeded_bank_account",
            name="Bank account linked (seeded) with Aadhaar",
            name_kn="ಆಧಾರ್ ಜೋಡಣೆಯಾದ ಬ್ಯಾಂಕ್ ಖಾತೆ",
            how_to_get="The scholarship is paid by DBT to the Aadhaar-seeded account. Ask your bank to seed Aadhaar if it isn't.",
            how_to_get_kn="ವಿದ್ಯಾರ್ಥಿವೇತನ ಆಧಾರ್ ಜೋಡಣೆಯಾದ ಖಾತೆಗೆ DBT ಮೂಲಕ ಬರುತ್ತದೆ. ಜೋಡಣೆ ಆಗಿಲ್ಲದಿದ್ದರೆ ನಿಮ್ಮ ಬ್ಯಾಂಕ್‌ನಲ್ಲಿ ಮಾಡಿಸಿ.",
            applies_to="Everyone",
        ),
        Document(
            code="nsp_otr",
            name="NSP One Time Registration (OTR) number",
            name_kn="NSP ಒಂದು ಬಾರಿ ನೋಂದಣಿ (OTR) ಸಂಖ್ಯೆ",
            how_to_get="Register once on the National Scholarship Portal to get an OTR number.",
            how_to_get_kn="ರಾಷ್ಟ್ರೀಯ ವಿದ್ಯಾರ್ಥಿವೇತನ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಒಮ್ಮೆ ನೋಂದಾಯಿಸಿ OTR ಸಂಖ್ಯೆ ಪಡೆಯಿರಿ.",
            link="https://scholarships.gov.in/",
            applies_to="SC, ST and OBC students (Social Welfare, Tribal Welfare, Backward Classes schemes)",
        ),
        Document(
            code="sats_id",
            name="SATS ID (student ID given by the school)",
            name_kn="SATS ಐಡಿ (ಶಾಲೆ ನೀಡುವ ವಿದ್ಯಾರ್ಥಿ ಸಂಖ್ಯೆ)",
            how_to_get="Your school gives it. Ask the school office.",
            how_to_get_kn="ನಿಮ್ಮ ಶಾಲೆ ನೀಡುತ್ತದೆ. ಶಾಲಾ ಕಚೇರಿಯಲ್ಲಿ ಕೇಳಿ.",
            applies_to="Everyone",
        ),
        Document(
            code="caste_certificate",
            name="Caste certificate (RD number)",
            name_kn="ಜಾತಿ ಪ್ರಮಾಣ ಪತ್ರ (RD ಸಂಖ್ಯೆ)",
            how_to_get="Issued by the Revenue Department (Nadakacheri). You enter its RD number in the application.",
            how_to_get_kn="ಕಂದಾಯ ಇಲಾಖೆ (ನಾಡಕಚೇರಿ) ನೀಡುತ್ತದೆ. ಅರ್ಜಿಯಲ್ಲಿ ಅದರ RD ಸಂಖ್ಯೆ ನಮೂದಿಸಬೇಕು.",
            link="https://ajsk.karnataka.gov.in/nkcv/",
            applies_to="Category-based schemes",
        ),
        Document(
            code="income_certificate",
            name="Income certificate (RD number)",
            name_kn="ಆದಾಯ ಪ್ರಮಾಣ ಪತ್ರ (RD ಸಂಖ್ಯೆ)",
            how_to_get="Issued by the Revenue Department (Nadakacheri). You enter its RD number in the application.",
            how_to_get_kn="ಕಂದಾಯ ಇಲಾಖೆ (ನಾಡಕಚೇರಿ) ನೀಡುತ್ತದೆ. ಅರ್ಜಿಯಲ್ಲಿ ಅದರ RD ಸಂಖ್ಯೆ ನಮೂದಿಸಬೇಕು.",
            link="https://ajsk.karnataka.gov.in/nkcv/",
            applies_to="Schemes with an income limit",
        ),
        Document(
            code="ews_certificate",
            name="EWS certificate (RD number)",
            name_kn="ಆರ್ಥಿಕವಾಗಿ ದುರ್ಬಲ ವರ್ಗ (EWS) ಪ್ರಮಾಣ ಪತ್ರ (RD ಸಂಖ್ಯೆ)",
            how_to_get="Issued by the Revenue Department (Nadakacheri).",
            how_to_get_kn="ಕಂದಾಯ ಇಲಾಖೆ (ನಾಡಕಚೇರಿ) ನೀಡುತ್ತದೆ.",
            link="https://ajsk.karnataka.gov.in/nkcv/",
            applies_to="EWS students, where applicable",
        ),
        Document(
            code="udid",
            name="Unique Disability ID (UDID)",
            name_kn="ವಿಶಿಷ್ಟ ಅಂಗವೈಕಲ್ಯ ಗುರುತಿನ ಚೀಟಿ (UDID)",
            how_to_get="Issued by the Government of India to persons with disabilities.",
            how_to_get_kn="ಭಾರತ ಸರ್ಕಾರ ಅಂಗವಿಕಲರಿಗೆ ನೀಡುತ್ತದೆ.",
            link="https://www.swavlambancard.gov.in/",
            applies_to="Students with disabilities",
        ),
        Document(
            code="unclean_occupation_certificate",
            name="Unclean occupation certificate",
            name_kn="ಅಶುಚಿ ವೃತ್ತಿ ಪ್ರಮಾಣ ಪತ್ರ",
            how_to_get="Issued by the competent authority, certifying the parent's occupation (manual scavenging, waste collection, tanning or flaying).",
            how_to_get_kn="ಪೋಷಕರ ವೃತ್ತಿಯನ್ನು ದೃಢೀಕರಿಸಿ ಸಕ್ಷಮ ಪ್ರಾಧಿಕಾರ ನೀಡುತ್ತದೆ.",
            applies_to="Pre-matric scheme for children of parents in unclean occupations",
        ),
    ]
}

COMMON_DOCUMENTS = ["aadhaar", "aadhaar_seeded_bank_account", "sats_id"]


def documents_for(codes: list[str]) -> list[Document]:
    return [DOCUMENTS[c] for c in codes if c in DOCUMENTS]
