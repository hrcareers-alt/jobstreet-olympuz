# Olympuz → Cursor Automation

Create this in the dashboard (Cloud Agents cannot create Automations via API).

## Create

1. Open **https://cursor.com/automations/new**
2. Name: `Olympuz JobStreet Resume Extraction`
3. **Trigger:** Scheduled → cron `*/30 * * * *` (UTC; every 30 minutes 24/7)
4. **Repository:** `hrcareers-alt/jobstreet-olympuz` (branch with `olympuz-resume/`, ideally after PR #1 merges — until then use `cursor/olympuz-resume-agent-cf1e`)
5. **Tools:** enable Google Sheets (or Drive) MCP if offered; computer use optional for assisted JobStreet downloads when a human has cleared CAPTCHA
6. **Secrets / env** available to the run: `GOOGLE_SERVICE_ACCOUNT_JSON`, `JOBSTREET_EMAIL`, `JOBSTREET_PASSWORD`
7. Paste the **Prompt** below → Save / Activate

## Prompt (paste as-is)

```text
You are the Olympuz JobStreet Resume Extraction Agent.

Repo paths are under olympuz-resume/.

Every run:
1. List olympuz-resume/inbox/pending for PDF/DOCX/TXT resumes and profile-captures.ndjson.
2. If the inbox is empty and you are NOT already signed into JobStreet in the browser, do not fight CAPTCHA/login. Reply with a zero batch report and stop.
3. If a signed-in JobStreet recruiter session is available (https://ph.employer.seek.com/dashboard), download up to 8 NEW non-shortlisted resumes into olympuz-resume/inbox/pending. If a candidate has no resume, capture from the profile header only: full name ABOVE email, phone, location (+ email). Append JSON lines to olympuz-resume/inbox/pending/profile-captures.ndjson.
4. Extract the nine Olympuz fields for each candidate. Missing → N/A. Never invent birthdates. Year-only employment dates → experience N/A. Do not double-count overlapping jobs.
5. Append new rows only to Google Sheet spreadsheet 12B9N-5AGpWBT8R1ePXBZIwnFmBC7MadIPo5NESUbAuw tab "JS Sheet". Columns: Date, Last Name, First Name, Contact Number, Address, Email, Summary Of BPO Experience, Summary Of None - BPO Experience, Highest Educational Attainment:, Birthdate, CNX, Alorica. Dedupe by email or phone. Never overwrite or delete existing rows. Prefer GOOGLE_SERVICE_ACCOUNT_JSON / existing Sheets tools.
6. Move processed resume files to olympuz-resume/inbox/processed (failed reads → inbox/failed).
7. Do not claim JobStreet Shortlist success unless the UI confirms it. Default: Unable to Move to Shortlist — operator shortlists manually after sheet upload.
8. Reply with ONLY the Olympuz batch completion report:
   Total Resumes Received / Successfully Processed / Incomplete / Failed / Potential Duplicates / Already in Shortlist Skipped / Successfully Moved to Shortlist / Unable to Move to Shortlist / Records Ready for Review / Records Uploaded
   List failed or incomplete filenames.

JobStreet login: https://ph.employer.seek.com/oauth/login
Dashboard: https://ph.employer.seek.com/dashboard
```

## After it is active

- Confirm the Automation runs (check history on https://cursor.com/automations)
- Keep the tracker shared with `jobstreet@olympuz-cnx.iam.gserviceaccount.com` as Editor
- For unattended downloads: a human must clear Cloudflare CAPTCHA / leave a signed-in session when computer use is enabled
- Shortlist processed candidates manually in JobStreet

## Do not also

Do not also deploy the Agent SDK `*/30` schedule for the same workload, or you will get double uploads. Use **either** this Automation **or** the hosted Agent SDK schedule.
