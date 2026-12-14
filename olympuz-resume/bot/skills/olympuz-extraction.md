---
description: Use when extracting Olympuz JobStreet resume fields, classifying BPO vs non-BPO experience, or preparing upload_candidates payloads.
---

# Olympuz extraction rules

## Source (human only)

1. Sign in at https://ph.employer.seek.com/oauth/login
2. Open https://ph.employer.seek.com/dashboard
3. Download resumes through authorized JobStreet UI only
4. Drop files into `inbox/pending`

Do not automate JobStreet clicking or shortlist moves. Credentials are for authorized human login only.

## Workflow

1. `list_pending_resumes`
2. Per file: `read_resume_text` → extract nine fields → `calculate_experience`
3. `upload_candidates` (append-only; dedupe email/phone)
4. `mark_resume_status` (`processed` or `failed`)
5. Always report **Unable to Move to Shortlist**

## Field rules

| Field | Rules |
| --- | --- |
| Last Name | Surname only |
| First Name | Given name only; no middle names/suffixes |
| Contact Number | Primary mobile; keep country code when present |
| Address | JobStreet profile Location only (map-pin / home location). Never parse from resume. |
| Email | Personal/primary email |
| BPO experience | Contact centers / shared services / outsourcing; merge overlaps |
| Non-BPO experience | Other employment; exclude unpaid internships/volunteer/education unless explicitly employment |
| Highest Educational Attainment | Highest **completed** level only |
| Birthdate | Explicit `MM/DD/YYYY` only; never infer from age; else `N/A` |

Missing/unclear → literal `N/A`. Never invent data.

## Address / Location (always)

**Address always comes from the JobStreet profile Location** (map-pin / home location), whether or not a resume exists. Do not use resume address lines for the Sheets Address column. Blank profile Location → `N/A`.

## No-resume profile fallback

When JobStreet has no downloadable resume, capture from the profile header only:

- Full name above email → Last Name / First Name
- Phone → Contact Number
- Map-pin location → Address (same rule as above)
- Email when visible

Leave experience, education, and birthdate as `N/A` unless explicitly stated (never infer tenure from profile blurbs). Persist captures in `inbox/pending/profile-captures.ndjson`.

## BPO classification

**BPO** when company/role signals contact-center or outsourcing (Concentrix, Alorica, Teleperformance, TaskUs, Sutherland, TELUS International, call center, customer care, shared services ops).

**non-BPO** for retail, hospitality, office admin outside BPO brands, teaching, freelance non-CC, etc. When unsure, prefer `non_bpo` unless the employer is a known BPO brand.

## Experience math

Pass periods to `calculate_experience`:

- Prefer `Month YYYY` or `MM/DD/YYYY`
- Ongoing: `end: "Present"`
- Year-only dates → category result `N/A`
- Overlaps within a category merge (no double count)
- Empty category → `0 years 0 months`

## Upload payload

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

Leave `cnx` / `alorica` empty unless the operator supplies them.

## Sheet policy

- Tab: `JS Sheet`
- Append only; never overwrite
- Dedupe on email **or** phone
- Without `GOOGLE_SERVICE_ACCOUNT_JSON`: outbox TSV + `Records Uploaded: 0` / `uploaded: false`
