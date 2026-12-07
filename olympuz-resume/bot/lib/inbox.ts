import fs from "node:fs/promises";
import path from "node:path";
import {
  INBOX_FAILED,
  INBOX_PENDING,
  INBOX_PROCESSED,
  OUTBOX_CSV,
} from "./paths.js";
import { extractResumeText, isSupportedResume } from "./resume-text.js";

async function ensureDirs(): Promise<void> {
  await Promise.all([
    fs.mkdir(INBOX_PENDING, { recursive: true }),
    fs.mkdir(INBOX_PROCESSED, { recursive: true }),
    fs.mkdir(INBOX_FAILED, { recursive: true }),
    fs.mkdir(OUTBOX_CSV, { recursive: true }),
  ]);
}

export type PendingResume = {
  filename: string;
  absolutePath: string;
  sizeBytes: number;
};

export async function listPendingResumes(): Promise<PendingResume[]> {
  await ensureDirs();
  const entries = await fs.readdir(INBOX_PENDING, { withFileTypes: true });
  const files: PendingResume[] = [];
  for (const entry of entries) {
    if (!entry.isFile()) continue;
    if (entry.name.startsWith(".")) continue;
    if (!isSupportedResume(entry.name)) continue;
    const absolutePath = path.join(INBOX_PENDING, entry.name);
    const stat = await fs.stat(absolutePath);
    files.push({
      filename: entry.name,
      absolutePath,
      sizeBytes: stat.size,
    });
  }
  return files.sort((a, b) => a.filename.localeCompare(b.filename));
}

export async function readPendingResume(filename: string): Promise<{
  filename: string;
  text: string;
  charCount: number;
}> {
  await ensureDirs();
  const safeName = path.basename(filename);
  const absolutePath = path.join(INBOX_PENDING, safeName);
  const text = await extractResumeText(absolutePath);
  if (!text) {
    throw new Error(`No extractable text in ${safeName}`);
  }
  return { filename: safeName, text, charCount: text.length };
}

async function moveFile(
  filename: string,
  destinationDir: string,
): Promise<string> {
  await ensureDirs();
  const safeName = path.basename(filename);
  const from = path.join(INBOX_PENDING, safeName);
  const stamp = new Date().toISOString().replace(/[:.]/g, "-");
  const to = path.join(destinationDir, `${stamp}__${safeName}`);
  await fs.rename(from, to);
  return to;
}

export async function markProcessed(filename: string): Promise<string> {
  return moveFile(filename, INBOX_PROCESSED);
}

export async function markFailed(filename: string): Promise<string> {
  return moveFile(filename, INBOX_FAILED);
}

export async function writeOutboxTsv(
  basename: string,
  contents: string,
): Promise<string> {
  await ensureDirs();
  const safe = path.basename(basename).replace(/[^\w.-]+/g, "_");
  const target = path.join(OUTBOX_CSV, safe);
  await fs.writeFile(target, contents, "utf8");
  return target;
}
