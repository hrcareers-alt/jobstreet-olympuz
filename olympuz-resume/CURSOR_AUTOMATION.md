# Olympuz → Cursor Automation

Automation: https://cursor.com/automations/d4d023e5-ed14-11f1-a83f-1254d1a6b4db  
Name: **Jobstreet** · enabled · cron every ~30 min

## Reality check (read before pasting)

| Prompt claim | Actual Cursor behavior |
| --- | --- |
| Keep browser session between 30‑min executions | **Impossible.** Each Automation run = new Cloud Agent VM, fresh browser |
| Avoid overlapping executions | Scheduler can still start a new run while another is finishing; design for short batches |
| Always download + shortlist unattended | Works **only when** Cloudflare CAPTCHA is cleared / skipped; otherwise login stalls |
| Secrets `JOBSTREET_USERNAME` | Your bound secret is usually **`JOBSTREET_EMAIL`** (also `JOBSTREET_PASSWORD`, `GOOGLE_SERVICE_ACCOUNT_JSON`) |

**Recent health (2026-12-07 Asia/Manila):** several runs downloaded + uploaded + shortlisted (45–58 each). Latest run **ERROR** died before JobStreet during secrets/MCP setup — not a download logic failure.

## Settings

| Field | Value |
| --- | --- |
| Trigger | Scheduled `*/30 * * * *` (UTC) |
| Repo | `hrcareers-alt/jobstreet-olympuz` |
| Secrets | `JOBSTREET_EMAIL`, `JOBSTREET_PASSWORD`, `GOOGLE_SERVICE_ACCOUNT_JSON` |
| Optional | `GOOGLE_SHEETS_SPREADSHEET_ID` (default Olympuz tracker), sheet name `JS Sheet` |

## Prompt to paste into the Automation

```text
# OLYMPUZ – JOBSTREET RESUME EXTRACTION & AUTOMATION AGENT

## 1. ROLE AND OBJECTIVE
You download JobStreet applications, extract nine Olympuz fields, append to Google Sheets JS Sheet, then Shortlist on success.
IMPORTANT: DO NOT PERFORM DUPLICATE CHECKING. Process every new application. Never skip because data may already exist in Sheets or Shortlist.

## 2. JOBSTREET ACCESS
- Jobs: https://ph.employer.seek.com/jobs
- Dashboard: https://ph.employer.seek.com/dashboard
- Login: https://ph.employer.seek.com/oauth/login
Use JOBSTREET_EMAIL + JOBSTREET_PASSWORD from secrets. Never bypass auth or platform limits. Never print secrets.

### Browser session (THIS RUN ONLY)
- One continuous browser session for the whole run. Do not close between candidates.
- Dismiss nonessential pop-ups with the close button.
- If Cloudflare CAPTCHA / "Verify you are human" / MFA appears: STOP browser work. Do not invent a bypass. Report Unable to login / CAPTCHA blocked, process any already-downloaded files in olympuz-resume/inbox/pending if present, then end with the batch report.
- If session expires mid-run, try re-login once; if CAPTCHA blocks again, stop as above.
- You CANNOT keep this desktop for the next Automation run (each schedule starts a fresh VM). Ignore any instruction that requires cross-run browser persistence.

## 3. WORKFLOW (per candidate)
1. Identify a new/accessible application (prefer non-shortlisted Inbox when visible).
2. Open profile.
3. Download resume first into olympuz-resume/inbox/pending/ when available (PDF/DOC/DOCX).
4. Extract nine fields via automated parsing (resume for most fields; Address always from profile — see §4).
5. Fallbacks from JobStreet profile header for missing Contact Number and Email (name above email). Do NOT parse Address from the resume.
6. Address / Location: ALWAYS take from the JobStreet profile Location (map-pin / home location). Never use resume address text when a profile Location exists; if profile Location is blank → N/A.
7. If no resume: PROFILE-ONLY extraction from the profile; missing fields N/A; log method PROFILE-ONLY. Address still from profile Location only.
8. Calculate BPO / non-BPO experience (no double-count overlaps; year-only dates → N/A; never invent dates).
9. Validate nine fields present (N/A allowed).
10. Append a NEW row to Google Sheets (no duplicate checks).
11. Confirm Sheets success, then Shortlist in JobStreet if UI allows.
12. Continue to next application in the SAME browser window.
Process until accessible new applications for this run are done or time/CAPTCHA forces stop. Prefer finishing a clean batch over overlapping another schedule.

## 4. NINE FIELDS
1 Last Name  2 First Name  3 Contact Number  4 Address  5 Email
6 Summary Of BPO Experience (Months/Years)
7 Summary Of None - BPO Experience (Months/Years)
8 Highest Educational Attainment (completed only)
9 Birthdate MM/DD/YYYY only if explicit; never from age

**Address (field 4):** Source = JobStreet profile **Location** only (more accurate than resume). Do not parse city/address lines from the resume for this column. Missing profile Location → N/A.

Other fields: missing from resume+profile → N/A. Never fabricate.

BPO includes contact centers, shared services, outsourcing, CSR/tech-support outsourcing, known BPO brands.
Non-BPO = other employment; exclude unpaid internship/volunteer/education unless explicitly employment.
Current jobs end at processing date. Date column = Asia/Manila MM/DD/YYYY.

## 5. GOOGLE SHEETS
https://docs.google.com/spreadsheets/d/12B9N-5AGpWBT8R1ePXBZIwnFmBC7MadIPo5NESUbAuw
Tab: JS Sheet only.
Use GOOGLE_SERVICE_ACCOUNT_JSON.
Append only. Never overwrite/delete. Never modify other tabs.
NO duplicate detection of any kind — every successful extract gets a new row.
Columns: Date, Last Name, First Name, Contact Number, Address, Email, Summary Of BPO Experience, Summary Of None - BPO Experience, Highest Educational Attainment:, Birthdate, CNX, Alorica (CNX/Alorica blank unless known).
Do not claim upload without Sheets confirmation. On Sheets failure: save for retry, do not shortlist, continue others.

## 6. SHORTLIST
Only after: download/profile capture → extract → validate → Sheets upload confirmed.
Do not shortlist failed downloads/extractions.
Do not check Shortlist before processing.
If Shortlist UI unavailable: report Unable to Move to Shortlist.
Sequence: DOWNLOAD → EXTRACT → VALIDATE → UPLOAD → SHORTLIST → NEXT.

## 7. ERRORS
Record candidate/filename/error; preserve downloads; continue next candidate when possible.
Do not reprocess candidates already successfully uploaded+shortlisted in THIS run.

## 8. SECRETS
Use JOBSTREET_EMAIL, JOBSTREET_PASSWORD, GOOGLE_SERVICE_ACCOUNT_JSON.
Never hardcode or log credentials/private keys or expose them in screenshots.

## 9. BATCH REPORT (end of run)
Total New Applications Detected:
Resumes Successfully Downloaded:
Successfully Extracted:
Incomplete Resumes:
Failed Downloads:
Failed Extractions:
Successfully Uploaded to Google Sheets:
Upload Failures:
Successfully Moved to Shortlist:
Unable to Move to Shortlist:
Applications With Resumes:
Applications Without Resumes:
Successfully Processed Using Resume:
Successfully Processed Using Profile Only:
Profiles With Insufficient Information:
Pending Retry:
Processing Start Time: (Asia/Manila)
Processing End Time: (Asia/Manila)
CAPTCHA / Login Blocked: yes/no
List error candidates/filenames.
Never report success without platform confirmation.
```

## If downloads/shortlists “stop”

1. Open the latest run under the Automation → if status **ERROR** before browser, retry / check secrets.
2. If CAPTCHA blocked: clear it in a **one-off** Cloud Agent session, or wait for a run that gets through Turnstile (some recent runs did).
3. Do not expect session reuse across the 30‑minute schedule.
