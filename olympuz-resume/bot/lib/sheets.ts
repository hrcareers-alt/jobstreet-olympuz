import { google } from "googleapis";
import {
  MISSING,
  SHEET_TAB,
  SPREADSHEET_ID_DEFAULT,
  type CandidateRecord,
} from "./types.js";

export type ExistingIndex = {
  emails: Set<string>;
  phones: Set<string>;
};

function spreadsheetId(): string {
  return process.env.GOOGLE_SHEETS_SPREADSHEET_ID || SPREADSHEET_ID_DEFAULT;
}

function normalizeEmail(value: string): string {
  return value.trim().toLowerCase();
}

function normalizePhone(value: string): string {
  return value.replace(/[^\d+]/g, "");
}

function loadServiceAccount():
  | { client_email: string; private_key: string }
  | null {
  const raw = process.env.GOOGLE_SERVICE_ACCOUNT_JSON;
  if (!raw || !raw.trim()) return null;
  try {
    const parsed = JSON.parse(raw) as {
      client_email?: string;
      private_key?: string;
    };
    if (!parsed.client_email || !parsed.private_key) return null;
    return {
      client_email: parsed.client_email,
      private_key: parsed.private_key.replace(/\\n/g, "\n"),
    };
  } catch {
    return null;
  }
}

async function sheetsClient() {
  const credentials = loadServiceAccount();
  if (!credentials) {
    throw new Error(
      "GOOGLE_SERVICE_ACCOUNT_JSON is missing or invalid. Add the secret, then share the tracker sheet with the service account email as Editor.",
    );
  }
  const auth = new google.auth.JWT({
    email: credentials.client_email,
    key: credentials.private_key,
    scopes: ["https://www.googleapis.com/auth/spreadsheets"],
  });
  return google.sheets({ version: "v4", auth });
}

export function manilaDateString(now = new Date()): string {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "Asia/Manila",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(now);
  const month = parts.find((p) => p.type === "month")?.value ?? "01";
  const day = parts.find((p) => p.type === "day")?.value ?? "01";
  const year = parts.find((p) => p.type === "year")?.value ?? "1970";
  return `${month}/${day}/${year}`;
}

export function candidateToRow(
  candidate: CandidateRecord,
  now = new Date(),
): (string | null)[] {
  return [
    manilaDateString(now),
    candidate.lastName || MISSING,
    candidate.firstName || MISSING,
    candidate.contactNumber || MISSING,
    candidate.address || MISSING,
    candidate.email || MISSING,
    candidate.bpoExperience || MISSING,
    candidate.nonBpoExperience || MISSING,
    candidate.highestEducation || MISSING,
    candidate.birthdate || MISSING,
    candidate.cnx ?? "",
    candidate.alorica ?? "",
  ];
}

export function toTsv(candidates: CandidateRecord[], now = new Date()): string {
  const header = [
    "Date",
    "Last Name",
    "First Name",
    "Contact Number",
    "Address",
    "Email",
    "Summary Of BPO Experience",
    "Summary Of None - BPO Experience",
    "Highest Educational Attainment:",
    "Birthdate",
    "CNX",
    "Alorica",
  ];
  const lines = [header.join("\t")];
  for (const candidate of candidates) {
    lines.push(
      candidateToRow(candidate, now)
        .map((cell) => String(cell ?? "").replace(/\t/g, " ").replace(/\n/g, " "))
        .join("\t"),
    );
  }
  return `${lines.join("\n")}\n`;
}

export async function loadExistingIndex(): Promise<ExistingIndex> {
  const sheets = await sheetsClient();
  const response = await sheets.spreadsheets.values.get({
    spreadsheetId: spreadsheetId(),
    range: `'${SHEET_TAB}'!B:F`,
  });
  const rows = response.data.values || [];
  const emails = new Set<string>();
  const phones = new Set<string>();
  for (let i = 1; i < rows.length; i++) {
    const row = rows[i] || [];
    const phone = String(row[2] || "");
    const email = String(row[4] || "");
    if (email && email !== MISSING) emails.add(normalizeEmail(email));
    if (phone && phone !== MISSING) phones.add(normalizePhone(phone));
  }
  return { emails, phones };
}

export function isDuplicate(
  candidate: CandidateRecord,
  index: ExistingIndex,
): boolean {
  const email = normalizeEmail(candidate.email || "");
  const phone = normalizePhone(candidate.contactNumber || "");
  if (email && email !== normalizeEmail(MISSING) && index.emails.has(email)) {
    return true;
  }
  if (phone && phone !== normalizePhone(MISSING) && index.phones.has(phone)) {
    return true;
  }
  return false;
}

export async function appendCandidates(
  candidates: CandidateRecord[],
): Promise<{ updatedRange?: string; uploaded: number }> {
  if (candidates.length === 0) return { uploaded: 0 };
  const sheets = await sheetsClient();
  const values = candidates.map((c) => candidateToRow(c));
  const response = await sheets.spreadsheets.values.append({
    spreadsheetId: spreadsheetId(),
    range: `'${SHEET_TAB}'!A:L`,
    valueInputOption: "RAW",
    insertDataOption: "INSERT_ROWS",
    requestBody: { values },
  });
  return {
    updatedRange: response.data.updates?.updatedRange || undefined,
    uploaded: candidates.length,
  };
}

export function serviceAccountConfigured(): boolean {
  return loadServiceAccount() !== null;
}
