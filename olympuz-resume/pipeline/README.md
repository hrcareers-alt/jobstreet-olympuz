# Live JobStreet batch pipeline (backup)

Python scripts used by the Cursor Automation cron. Copied here so they survive across VMs.

| File | Role |
| --- | --- |
| `run_batch.py` | Inbox download → extract → Sheets append → Shortlist |
| `login_once.py` | Employer sign-in via Chrome CDP |
| `cdp.py` | Chrome DevTools Protocol helper |
| `jobs-post.json` | Jobs GraphQL POST envelope |
| `fetch-app-1.json` | FetchApplications GraphQL POST envelope |

Secrets stay in Cloud Agent env: `JOBSTREET_EMAIL`, `JOBSTREET_PASSWORD`, `GOOGLE_SERVICE_ACCOUNT_JSON`.

Typical run (on an Automation VM with Chrome already up):

```bash
cp olympuz-resume/pipeline/* /tmp/olympuz-work/
cd /tmp/olympuz-work && python3 -u login_once.py && python3 -u run_batch.py
```

See `INDEX.md` for recovery provenance and hashes.
