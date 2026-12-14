---
cron: "*/30 * * * *"
---

Run the Olympuz JobStreet resume inbox batch now (24/7 every 30 minutes UTC).

1. Call `list_pending_resumes`.
2. If none, reply with a batch report of zeros and stop.
3. For each pending file, call `read_resume_text`, extract the nine Olympuz fields independently, and use `calculate_experience` for BPO vs non-BPO totals. Use `N/A` when unsure. Never invent birthdates or dates. If `profile-captures.ndjson` exists, also upload profile-only candidates (name above email + phone + location; other fields `N/A` when no resume).
4. Call `upload_candidates` with all validated candidates (include `sourceFilename`).
5. For each successfully handled file, call `mark_resume_status` with `processed`. For unreadable files, use `failed`.
6. JobStreet Shortlist cannot be automated — set Successfully Moved to Shortlist to 0 and Unable to Move to Shortlist to the count of successfully processed candidates. Remind the operator to shortlist manually at https://ph.employer.seek.com/dashboard after login at https://ph.employer.seek.com/oauth/login.
7. Reply with only the batch completion report fields required by Olympuz, plus failed/incomplete filenames.
