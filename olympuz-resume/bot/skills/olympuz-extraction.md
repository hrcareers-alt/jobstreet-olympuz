---
name: olympuz-extraction
description: Rules for extracting Olympuz's nine JobStreet resume fields and calculating BPO vs non-BPO experience.
---

# Olympuz extraction rules

## Source

Only process resumes legitimately downloaded from JobStreet:

1. Login https://ph.employer.seek.com/oauth/login
2. Dashboard https://ph.employer.seek.com/dashboard
3. Download via authorized UI
4. Drop files into `inbox/pending`

## Field rules

- **Last Name**: surname only
- **First Name**: given name only; no middle names/suffixes
- **Contact Number**: primary mobile; keep country code when present
- **Address**: stated residential/current address only
- **Email**: personal/primary email
- **BPO experience**: contact centers, shared services, outsourcing; merge overlaps
- **Non-BPO experience**: other employment only; exclude unpaid internships/volunteer/education unless explicitly employment
- **Highest Educational Attainment**: highest **completed** level (unfinished degree ≠ completed)
- **Birthdate**: explicit only, `MM/DD/YYYY`; else `N/A`

## Experience math

- Current roles end at processing time (Asia/Manila date for the Date column)
- Prefer Month+Year or full dates; year-only → experience `N/A`
- Do not double-count overlapping intervals within a category
