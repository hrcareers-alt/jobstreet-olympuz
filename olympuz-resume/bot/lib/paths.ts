import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));

/** Project root: olympuz-resume/ */
export const PROJECT_ROOT = path.resolve(here, "../..");

export const INBOX_PENDING = path.join(PROJECT_ROOT, "inbox", "pending");
export const INBOX_PROCESSED = path.join(PROJECT_ROOT, "inbox", "processed");
export const INBOX_FAILED = path.join(PROJECT_ROOT, "inbox", "failed");
export const OUTBOX_CSV = path.join(PROJECT_ROOT, "outbox");
