# Olympuz JobStreet pipeline recovery

Recovered complete Python pipeline sources from cloud-agent transcripts into `/tmp/olympuz-pipeline-backup/`.

## Sources

| bcId | role |
|---|---|
| `bc-feee4e41-bc4c-49ec-8ecf-fe96ede630e7` | `run_batch.py` base heredoc (`cat > ... << 'ENDSCRIPT'`, 1358 logical lines); `jobs-post.json` / `gql-2.json` full read (2160 bytes); `cdp.py` write |
| `bc-c9683a1d-4591-4cba-a526-2cb620bfd545` | Four applied `search_replace` diffs on `run_batch.py` (tool results 145, 147, 149, 213) |
| `bc-3664af3f-b9a3-4012-afac-58ba4c6e2805` | Full `cdp.py` read; two overlapping `login_once.py` reads stitched; full `fetch-app-1.json` memory read; validation windows for `run_batch.py` |
| `bc-2d7c57b3-a159-59f5-ae15-8ad9c0be9fac` / `bc-9c878edc-1996-50a9-9f6f-4b9e34aa4d78` | Prior recovery agents documenting the same stitch (target sha256s) |
| `bc-63e03c0d-15b6-443d-b29d-9d3b08b02cb7` | Newer pipeline copy noted at **1448 lines / ~63757 bytes**, but transcript only has partial read windows — **not** recoverable as a complete file. Kept the complete 1400-line version instead. |

## Files

| file | logical lines | bytes | trailing newline | sha256 | py_compile |
|---|---:|---:|---|---|---|
| `run_batch.py` | 1400 | 61954 | no | `6255359eb42082b28e99782ce8df9d44e91ae0e4e18ec403a39f118264830617` | pass |
| `cdp.py` | 33 | 1485 | yes | `3fa1d5e5a1b35b2aa91987626ddfb48f69b541c114064167be8ef53a0a01d336` | pass |
| `login_once.py` | 138 | 5105 | yes | `9a3ddff6f28d4d4b00a4e48e19283cfc240c5166a06d8b7eaf595fd1a22c6e10` | pass |
| `jobs-post.json` | 1 | 2160 | no | `317556b8aa46021dab88a29b2807241d227ea8ac2ef6f8a6fc32107193bda587` | n/a |
| `fetch-app-1.json` | 1 | 9939 | no | `c5688bfd7cf858ee272d8dbc90dc0b2043ea18af49e66ffb9b59379a6451a2b1` | n/a |

## Notes

- **No secrets / PII** were written: scripts read credentials from env vars (`JOBSTREET_EMAIL`, `JOBSTREET_PASSWORD`, `GOOGLE_SERVICE_ACCOUNT_JSON`); JSON bodies are GraphQL operation envelopes (Jobs / FetchApplications) with structural variables only (jobId, pagination, filters).
- `run_batch.py` matches prior recovery hash `6255359e…0617` (feee heredoc + four c968 patches).
- `cdp.py` / `login_once.py` match prior recovery hashes `3fa1d5e5…d336` / `9a3ddff6…6e10`.
- `jobs.json` (16 job id stubs) existed in the run transcript but was not requested for this backup.
