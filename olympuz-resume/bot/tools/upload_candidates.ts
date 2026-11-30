import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";
import { writeOutboxTsv } from "../lib/inbox.js";
import {
  appendCandidates,
  isDuplicate,
  loadExistingIndex,
  serviceAccountConfigured,
  toTsv,
  type ExistingIndex,
} from "../lib/sheets.js";
import { formatNineFields, normalizeCandidate } from "../lib/validate.js";
import { MISSING, type CandidateRecord } from "../lib/types.js";

const candidateSchema = z.object({
  lastName: z.string(),
  firstName: z.string(),
  contactNumber: z.string(),
  address: z.string(),
  email: z.string(),
  bpoExperience: z.string(),
  nonBpoExperience: z.string(),
  highestEducation: z.string(),
  birthdate: z.string().describe("MM/DD/YYYY or N/A"),
  sourceFilename: z.string().optional(),
  cnx: z.string().optional(),
  alorica: z.string().optional(),
});

export default defineTool({
  description:
    "Append validated Olympuz candidates to Google Sheet JS Sheet after email/phone dedupe. Never overwrites rows. If GOOGLE_SERVICE_ACCOUNT_JSON is missing, writes a TSV review file to outbox and reports Records Uploaded: 0.",
  inputSchema: z.object({
    candidates: z.array(candidateSchema).min(1),
  }),
  async execute({ candidates }) {
    const accepted: CandidateRecord[] = [];
    const incomplete: Array<{ sourceFilename?: string; issues: string[] }> = [];
    const invalid: Array<{ sourceFilename?: string; issues: string[] }> = [];
    const batchDuplicates: Array<{
      sourceFilename?: string;
      email: string;
      contactNumber: string;
    }> = [];
    const seenEmails = new Set<string>();
    const seenPhones = new Set<string>();

    for (const raw of candidates) {
      const result = normalizeCandidate(raw);
      if (result.incomplete) {
        incomplete.push({
          sourceFilename: result.candidate.sourceFilename,
          issues: result.issues,
        });
        continue;
      }
      if (!result.ok) {
        invalid.push({
          sourceFilename: result.candidate.sourceFilename,
          issues: result.issues,
        });
        continue;
      }

      const emailKey = result.candidate.email.trim().toLowerCase();
      const phoneKey = result.candidate.contactNumber.replace(/[^\d+]/g, "");
      const emailDup =
        emailKey &&
        emailKey !== MISSING.toLowerCase() &&
        seenEmails.has(emailKey);
      const phoneDup =
        phoneKey &&
        phoneKey !== MISSING.replace(/[^\d+]/g, "") &&
        seenPhones.has(phoneKey);
      if (emailDup || phoneDup) {
        batchDuplicates.push({
          sourceFilename: result.candidate.sourceFilename,
          email: result.candidate.email,
          contactNumber: result.candidate.contactNumber,
        });
        continue;
      }
      if (emailKey && emailKey !== MISSING.toLowerCase()) {
        seenEmails.add(emailKey);
      }
      if (phoneKey && phoneKey !== MISSING.replace(/[^\d+]/g, "")) {
        seenPhones.add(phoneKey);
      }
      accepted.push(result.candidate);
    }

    let sheetDuplicates: CandidateRecord[] = [];
    let toUpload = accepted;
    let existing: ExistingIndex | null = null;
    const sheetsReady = serviceAccountConfigured();

    if (sheetsReady && accepted.length > 0) {
      try {
        existing = await loadExistingIndex();
        sheetDuplicates = accepted.filter((c) => isDuplicate(c, existing!));
        toUpload = accepted.filter((c) => !isDuplicate(c, existing!));
      } catch (error) {
        const stamp = new Date().toISOString().replace(/[:.]/g, "-");
        const outboxPath = await writeOutboxTsv(
          `review-sheet-access-${stamp}.tsv`,
          toTsv(accepted),
        );
        return {
          ok: false,
          uploaded: false,
          mode: "outbox_fallback",
          recordsUploaded: 0,
          recordsReadyForReview: accepted.length,
          outboxPath,
          message:
            error instanceof Error
              ? error.message
              : "Failed to read Google Sheet for duplicate check.",
          hint: "Share the tracker sheet with the service account email as Editor, then retry. Outbox TSV saved for review.",
          preview: accepted.map(formatNineFields),
        };
      }
    }

    if (!sheetsReady) {
      const stamp = new Date().toISOString().replace(/[:.]/g, "-");
      const outboxPath = await writeOutboxTsv(
        `review-${stamp}.tsv`,
        toTsv(accepted),
      );
      return {
        ok: true,
        uploaded: false,
        mode: "outbox_review",
        recordsUploaded: 0,
        recordsReadyForReview: accepted.length,
        incompleteCount: incomplete.length,
        invalidCount: invalid.length,
        potentialDuplicateCandidates:
          batchDuplicates.length + sheetDuplicates.length,
        alreadyInSheetSkipped: 0,
        outboxPath,
        message:
          "GOOGLE_SERVICE_ACCOUNT_JSON is not set on this host. Wrote TSV for human review. Records Uploaded: 0.",
        incomplete,
        invalid,
        batchDuplicates,
        preview: accepted.map(formatNineFields),
      };
    }

    try {
      const appendResult = await appendCandidates(toUpload);
      // Register newly uploaded keys so a single call stays consistent
      if (existing) {
        for (const c of toUpload) {
          const email = c.email.trim().toLowerCase();
          const phone = c.contactNumber.replace(/[^\d+]/g, "");
          if (email && email !== MISSING.toLowerCase()) existing.emails.add(email);
          if (phone && phone !== MISSING.replace(/[^\d+]/g, "")) {
            existing.phones.add(phone);
          }
        }
      }
      return {
        ok: true,
        uploaded: appendResult.uploaded > 0,
        mode: "google_sheets",
        recordsUploaded: appendResult.uploaded,
        recordsReadyForReview: 0,
        updatedRange: appendResult.updatedRange,
        incompleteCount: incomplete.length,
        invalidCount: invalid.length,
        potentialDuplicateCandidates:
          batchDuplicates.length + sheetDuplicates.length,
        alreadyInSheetSkipped: sheetDuplicates.length,
        incomplete,
        invalid,
        batchDuplicates,
        sheetDuplicates: sheetDuplicates.map((c) => ({
          sourceFilename: c.sourceFilename,
          email: c.email,
          contactNumber: c.contactNumber,
        })),
        message:
          appendResult.uploaded > 0
            ? `Appended ${appendResult.uploaded} new row(s) to JS Sheet. Existing rows were not overwritten.`
            : "No new rows appended (all candidates were duplicates, incomplete, or invalid).",
      };
    } catch (error) {
      const stamp = new Date().toISOString().replace(/[:.]/g, "-");
      const outboxPath = await writeOutboxTsv(
        `review-failed-upload-${stamp}.tsv`,
        toTsv(toUpload),
      );
      return {
        ok: false,
        uploaded: false,
        mode: "outbox_fallback",
        recordsUploaded: 0,
        recordsReadyForReview: toUpload.length,
        outboxPath,
        message:
          error instanceof Error
            ? error.message
            : "Google Sheets append failed.",
        hint: "Confirm sheet share + tab name JS Sheet, then retry. Outbox TSV saved for review.",
      };
    }
  },
});
