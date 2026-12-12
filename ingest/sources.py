"""Where scheme data may come from: official government sites only.

Aggregator sites (scholarship blogs, coaching sites, news) may help you find a
scheme's name, but never use them as the source for rules, amounts or
deadlines: they go stale and disagree with each other. Every fact in
data/schemes/ must trace back to a URL on this list's domains.

`verified=False` means the URL came from search results and hasn't been
opened and checked by hand yet. Check it on day 2 before fetching.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.schemas import is_official_url


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    covers: str
    verified: bool = False


SOURCES: list[Source] = [
    Source(
        name="myScheme (central + state scheme directory)",
        url="https://www.myscheme.gov.in/",
        covers="Scheme descriptions and eligibility for central and Karnataka schemes",
    ),
    Source(
        name="National Scholarship Portal (NSP)",
        url="https://scholarships.gov.in/",
        covers="Central pre-matric, post-matric and merit scholarships",
    ),
    Source(
        name="Karnataka State Scholarship Portal (SSP), pre-matric",
        url="https://ssp.karnataka.gov.in/",
        covers="Karnataka pre-matric scholarships",
    ),
    Source(
        name="Karnataka SSP, post-matric",
        url="https://ssp.postmatric.karnataka.gov.in/",
        covers="Karnataka post-matric scholarships, including Vidyasiri",
    ),
    Source(
        name="Karnataka Backward Classes Welfare Department",
        url="https://bcwd.karnataka.gov.in/",
        covers="Vidyasiri and other scholarships for backward classes",
    ),
    Source(
        name="Open Government Data Platform",
        url="https://data.gov.in/",
        covers="Check here first for official datasets before fetching pages",
    ),
]

# Add next, after finding their official URLs on day 2: Karnataka Social
# Welfare (SC), Tribal Welfare (ST), Minorities Welfare, and the Karnataka
# Building and Other Construction Workers Welfare Board (scholarships for
# workers' children).

for _s in SOURCES:
    assert is_official_url(_s.url), f"not an official URL: {_s.url}"
