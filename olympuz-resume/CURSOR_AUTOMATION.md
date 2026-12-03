# Olympuz → Cursor Automation

Create/update at https://cursor.com/automations

## Why login broke

Each Automation run is a **new Cloud Agent VM** (fresh browser, no cookies). After several automated JobStreet logins, Cloudflare usually starts forcing CAPTCHA every time. That is expected — not something the bot can “remember” across runs.

**Recommended split**
- **Scheduled Automation (every 30 min):** process `inbox/pending` + upload to JS Sheet only. **Do not log into JobStreet.**
- **Human / one-off Cloud Agent:** you clear CAPTCHA once, download/shortlist in that session, drop files into inbox (or tell the agent to continue while signed in).

## Settings

| Field | Value |
| --- | --- |
| Name | Olympuz JobStreet Resume Extraction |
| Trigger | Scheduled cron `*/30 * * * *` (UTC) |
| Repository | `hrcareers-alt/jobstreet-olympuz` |
| Secrets | `GOOGLE_SERVICE_ACCOUNT_JSON` (JobStreet secrets optional; not needed for inbox-only runs) |

## Prompt A — Scheduled every 30 min (paste this; inbox-only, no JobStreet login)

```text
OLYMPUZ – JOBSTREET RESUME EXTRACTION AGENT (INBOX-ONLY SCHEDULED RUN)

ROLE
Extract candidate data from files already in olympuz-resume/inbox/pending and append to Google Sheet tab "JS Sheet".

DO NOT open JobStreet. DO NOT log in. DO NOT solve CAPTCHA. This run must not use the browser for JobStreet.

SOURCE
1. List olympuz-resume/inbox/pending for PDF/DOCX/TXT and profile-captures.ndjson.
2. If empty: reply with a zero batch report and stop.
3. Process each file independently.

NINE FIELDS (all required; missing → N/A; never invent)
1. Last Name
2. First Name
3. Contact Number
4. Address
5. Email
6. Summary Of BPO Experience (Months/Years)
7. Summary Of None - BPO Experience (Months/Years)
8. Highest Educational Attainment (highest COMPLETED only)
9. Birthdate (MM/DD/YYYY only if explicit; never from age)

EXPERIENCE
- BPO = contact centers / shared services / outsourcing / known BPO brands
- Non-BPO = other employment
- No double-counting overlaps
- Year-only dates → experience N/A
- Current roles end at processing date; Date column = Asia/Manila MM/DD/YYYY

SHEETS
- Spreadsheet: 12B9N-5AGpWBT8R1ePXBZIwnFmBC7MadIPo5NESUbAuw
- Tab: JS Sheet only
- Append only; never overwrite/delete
- Columns: Date, Last Name, First Name, Contact Number, Address, Email, Summary Of BPO Experience, Summary Of None - BPO Experience, Highest Educational Attainment:, Birthdate, CNX, Alorica
- Use GOOGLE_SERVICE_ACCOUNT_JSON
- NO duplicate checks — append even if similar candidates may exist
- Do not claim upload unless Sheets confirms

AFTER SUCCESS
- Move processed files to olympuz-resume/inbox/processed (failed → inbox/failed)
- Shortlist stays manual for the operator (report Unable to Move to Shortlist)

REPORT ONLY
Total Resumes Received:
Successfully Processed:
Incomplete Resumes:
Failed Extractions:
Potential Duplicate Candidates: N/A (disabled)
Already in Shortlist / Skipped: 0
Successfully Moved to Shortlist: 0
Unable to Move to Shortlist: <processed count>
Records Ready for Review:
Records Uploaded:
List failed/incomplete filenames.
```

## Prompt B — One-off Cloud Agent when YOU can clear CAPTCHA (browser assist)

Use this only in a manual Cloud Agent / assisted run after you are signed in (or ready to click CAPTCHA once).

```text
OLYMPUZ – JOBSTREET BROWSER ASSIST (SINGLE CONTINUOUS SESSION)

Keep the JobStreet browser open for THIS run only. Do not close between candidates.
Login: https://ph.employer.seek.com/oauth/login
Dashboard: https://ph.employer.seek.com/dashboard

If CAPTCHA appears: stop and ask the operator to click it; then continue in the same window.
If popup: close it and continue.
Do not bypass CAPTCHA/MFA.

For up to 10 new non-shortlisted candidates:
1. Download resume to olympuz-resume/inbox/pending/ when available
2. Extract nine Olympuz fields
3. If resume missing address/email/phone → use JobStreet profile header (name above email, phone, location)
4. If no resume → profile-only capture those fields; other fields N/A
5. Append to JS Sheet (same spreadsheet/tab rules as inbox-only; NO duplicate checks)
6. Shortlist only after sheet upload confirms
7. Stay in same browser; Next candidate

Then process any remaining inbox files and give the batch report.
```

## Operator workflow (stable)

1. You (or a one-off agent after CAPTCHA) download resumes → `olympuz-resume/inbox/pending/`
2. Scheduled Automation every 30 min empties the inbox into **JS Sheet**
3. You shortlist processed candidates in JobStreet when convenient
