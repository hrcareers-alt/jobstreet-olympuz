import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";
import { markFailed, markProcessed } from "../lib/inbox.js";

export default defineTool({
  description:
    "Move a pending resume file to inbox/processed or inbox/failed after extraction/upload handling.",
  inputSchema: z.object({
    filename: z.string().describe("Exact filename from list_pending_resumes"),
    status: z.enum(["processed", "failed"]),
    reason: z
      .string()
      .optional()
      .describe("Optional note for failed moves (returned only; not written to disk)."),
  }),
  async execute({ filename, status, reason }) {
    try {
      const movedTo =
        status === "processed"
          ? await markProcessed(filename)
          : await markFailed(filename);
      return {
        ok: true,
        filename,
        status,
        movedTo,
        reason: reason || null,
      };
    } catch (error) {
      return {
        ok: false,
        filename,
        status,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  },
});
