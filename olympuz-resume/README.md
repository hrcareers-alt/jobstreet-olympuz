# olympuz-resume

Agent SDK project that extracts Olympuz JobStreet candidate fields from authorized resume downloads and appends them to Google Sheets.

## What it does

1. Reads resumes from `inbox/pending` (PDF / DOCX / TXT)
2. Extracts nine Olympuz fields (`N/A` when missing)
3. Calculates non-overlapping BPO vs non-BPO experience
4. Appends new rows to Google Sheet tab `JS Sheet` (dedupe by email/phone; never overwrites)
5. Moves files to `inbox/processed` or `inbox/failed`
6. Reports **Unable to Move to Shortlist** — JobStreet UI shortlist cannot be automated from code

Sheet: [Olympuz JS tracker](https://docs.google.com/spreadsheets/d/12B9N-5AGpWBT8R1ePXBZIwnFmBC7MadIPo5NESUbAuw) · tab `JS Sheet`

## Schedule

`bot/schedules/upload-every-30m.md` runs on cron `*/30 * * * *` (UTC) after the agent is deployed. Schedules do not auto-fire under `agent-sdk dev`.

## Secrets

Bind these on the hosted agent (values never belong in the repo):

| Secret | Purpose |
| --- | --- |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Service account JSON for Sheets append |
| `JOBSTREET_EMAIL` | Authorized human login reference only |
| `JOBSTREET_PASSWORD` | Authorized human login reference only |

Optional: `GOOGLE_SHEETS_SPREADSHEET_ID` (defaults to the Olympuz tracker id).

When `GOOGLE_SERVICE_ACCOUNT_JSON` is unset locally, `upload_candidates` writes a TSV under `outbox/` and reports `Records Uploaded: 0`.

Share the Google Sheet with the service account email as **Editor**.

## Local loop

```bash
cd olympuz-resume
npm install
npm run check
npx @grok/agent-sdk@0.7.4 validate --dir .
npx @grok/agent-sdk@0.7.4 info --dir . --json
```

Drop sample resumes into `inbox/pending/`, then:

```bash
npx @grok/agent-sdk@0.7.4 run --dir . --message "Process pending resumes per Olympuz rules."
```

## Layout

| Path | Role |
| --- | --- |
| `bot/instructions.md` | Always-on Olympuz rules |
| `bot/skills/olympuz-resume-extraction.md` | Field / experience procedure |
| `bot/tools/*` | list / read / calculate / upload / mark status |
| `bot/lib/*` | Sheets, inbox, experience math |
| `bot/schedules/upload-every-30m.md` | 30-minute upload cron |
| `inbox/{pending,processed,failed}` | Resume drop folders |
| `outbox/` | TSV review fallback |
| `fixtures/resumes/` | Sample resume text |
| `evals/` | Smoke evals |

## Manual steps after deploy

1. Share the tracker sheet with the service account email (Editor)
2. Confirm secrets are bound on the hosted agent
3. Drop authorized JobStreet resume downloads into `inbox/pending`
4. Deploy so the `*/30 * * * *` schedule can fire
5. Shortlist moves remain a human JobStreet step
