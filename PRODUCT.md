# Product

<!-- impeccable:product-schema 1 -->

> Written during an unattended build: the owner asked for the whole product to be
> built while away. Lines marked *(inferred)* come from the brief and the code, not
> from an interview, and are open to correction.

## Platform

web

## Stack

Delegated: plain HTML, CSS and JavaScript in `web/`, served by the FastAPI app, with no
build step. *(inferred)* Reason: one small surface, and an open-source repo where
anyone should be able to run it with only Python.

## Users

- **Students in Karnataka** (Class 1 to PhD) and **their parents**, who want to know
  which state scholarships they can claim and what to do next. *(inferred)* Parents
  often handle the application, so they ask on the student's behalf.
- They are often on a phone, sometimes on a cyber-café or college desktop. Many are
  more comfortable reading Kannada than English. *(inferred)*
- A second audience: people reviewing the project (recruiters, engineers) who want to
  see the multi-agent system working. The live agent graph is for them, and it also
  shows students why an answer can be trusted.

## Product Purpose

Yojana Mitra finds the Karnataka State Scholarship Portal (SSP) schemes a student is
eligible for. It asks only the questions that change the answer, shows the official
rule behind every verdict, and lists the documents to collect. It is a success when a
student leaves knowing which schemes to apply for, what is still unknown, and where to
apply.

## Positioning

Every verdict can be traced to quoted official text. Rules are extracted from
`*.gov.in` / `*.nic.in` pages only, checked by code rather than by a model, and the
system never says "eligible" on a guess. The reasoning runs as visible agents (intake,
searchers, per-scheme checkers, judge, writer, verifier), so the work is shown, not
claimed.

## Operating Context

- Applications happen on the official SSP portal (ssp.karnataka.gov.in); this tool
  only points there. It does not apply on anyone's behalf.
- Documents students deal with: Aadhaar, an Aadhaar-seeded bank account, SATS ID, NSP
  OTR, caste/income/EWS certificates (RD numbers), UDID, and an unclean-occupation
  certificate.
- Categories follow Karnataka's own scheme: Cat-1, 2A, 2B, 3A, 3B, SC, ST, General.
- Academic year 2026-27. Deadlines are per department.

## Capabilities and Constraints

- Covers 46 SSP schemes (pre-matric and post-matric) across departments; 6 more are listed on SSP but not yet extracted, and 2 publish no eligibility table.
- Bilingual: English and Kannada (ಕನ್ನಡ), switchable at any time.
- Answers can be typed in free text or given with answer buttons.
- No accounts and no personal identifiers: the profile stores no names, phone numbers
  or Aadhaar numbers. Sessions are in memory and expire.
- Runs on free-tier LLM quotas. When the model is unavailable, the app still answers
  with template text, because the eligibility checking itself is code.
- Extracted rules are **not yet human-verified**. The UI must say so.

## Brand Commitments

- Clearly unofficial: not a government site. No government emblems, seals or logos.
- Name: Yojana Mitra (ಯೋಜನಾ ಮಿತ್ರ, "scheme friend").

## Evidence on Hand

- Real scheme data: `data/schemes/*.json`, with quoted eligibility text in English and
  Kannada, department, deadline and official source URLs.
- No testimonials, user counts or accuracy figures exist. Do not invent them.

## Product Principles

1. Show the rule, not just the verdict: every pass or fail cites the official text.
2. Never guess "eligible". Unknown stays unknown, and the next question resolves it.
3. Ask less: only questions that change some scheme's answer.
4. Kannada is a first-class language, not a translation afterthought.
5. Always point to the official portal, and be honest about what is unverified.

## Accessibility & Inclusion

- Readable on low-end Android phones over slow connections: small payload, no heavy
  libraries, system fonts that render Kannada well. *(inferred)*
- WCAG AA contrast; full keyboard use; answer buttons with large touch targets.
- Kannada script needs taller line heights than Latin.
