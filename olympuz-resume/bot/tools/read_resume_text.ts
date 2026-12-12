import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";
import { readPendingResume } from "../lib/inbox.js";

export default defineTool({
  description:
    "Extract plain text from one pending resume file (PDF/DOCX/TXT) for Olympuz field extraction.",
  inputSchema: z.object({
    filename: z.string().describe("Exact filename from list_pending_resumes"),
  }),
  async execute({ filename }) {
    try {
      const result = await readPendingResume(filename);
      const truncated =
        result.text.length > 24000
          ? `${result.text.slice(0, 24000)}\n\n[truncated]`
          : result.text;
      return {
        ok: true,
        filename: result.filename,
        charCount: result.charCount,
        text: truncated,
      };
    } catch (error) {
      return {
        ok: false,
        filename,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  },
});
