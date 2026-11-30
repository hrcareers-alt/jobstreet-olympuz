---
description: Use when extracting Olympuz JobStreet resume fields, classifying BPO vs non-BPO experience, or preparing upload_candidates payloads.
---

# Olympuz resume extraction

## Workflow

1. `list_pending_resumes`
2. For each file: `read_resume_text` → extract fields → `calculate_experience` → collect record
3. `upload_candidates` once per batch (or per file if safer)
4. `mark_resume_status` per file
5. Report shortlist as **Unable to Move to Shortlist** (not automatable)

## Field extraction

| Field | Rules |
| --- | --- |
| Last / First Name | Prefer legal name from header or contact block. Last name = surname only. First name = given name only; exclude middle names and suffixes. |
| Contact Number | Keep country/mobile format as written. Digits + leading `+` only when present. |
| Address | City/province/country as written. Do not invent postal codes. |
| Email | Lowercase preferred; must look like an email or `N/A`. |
| Highest Educational Attainment | Highest completed level only (e.g. Bachelor of Science in IT). Not school list dumps. |
| Birthdate | Exact `MM/DD/YYYY` only when the resume states a full date. Never derive from age. Else `N/A`. |
| BPO / Non-BPO experience | Build employment periods, classify, then call `calculate_experience`. |

Use literal `N/A` for any missing field. Do not leave blanks.

## BPO classification

Treat as **BPO** when company or role clearly signals contact-center / outsourcing work (e.g. Concentrix, Alorica, Teleperformance, TaskUs, Sutherland, TELUS International, call center, customer care agent, shared services ops).

Treat as **non-BPO** for retail, hospitality, office admin outside BPO brands, teaching, freelance non-CC, etc.

When unsure, prefer `non_bpo` unless the employer is a known BPO brand.

## Experience math

Pass periods to `calculate_experience`:

- `start` / `end`: prefer `Month YYYY` or `MM/DD/YYYY`
- Ongoing roles: `end: "Present"`
- Year-only dates are invalid → tool returns `N/A` for that category
- Overlaps within a category are merged (no double count)
- Empty category → `0 years 0 months`

Format examples: `2 years 3 months`, `0 years 0 months`, `N/A`.

## Upload payload shape

```json
{
  "lastName": "...",
  "firstName": "...",
  "contactNumber": "...",
  "address": "...",
  "email": "...",
  "bpoExperience": "...",
  "nonBpoExperience": "...",
  "highestEducation": "...",
  "birthdate": "MM/DD/YYYY or N/A",
  "sourceFilename": "resume.pdf"
}
```

Leave `cnx` / `alorica` empty unless the operator explicitly supplies values.

## Sheet policy

- Tab: `JS Sheet`
- Append only; never update/overwrite existing rows
- Dedupe on email **or** phone match
- Without `GOOGLE_SERVICE_ACCOUNT_JSON`: expect outbox TSV + `Records Uploaded: 0`

## JobStreet shortlist

Do **not** automate JobStreet UI clicking. Credentials exist for authorized human login only. Always count shortlist outcomes as Unable to Move to Shortlist.
