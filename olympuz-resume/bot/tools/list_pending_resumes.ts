import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";
import { listPendingResumes } from "../lib/inbox.js";

export default defineTool({
  description:
    "List JobStreet resume files waiting in inbox/pending that have not been processed yet.",
  inputSchema: z.object({}),
  async execute() {
    const files = await listPendingResumes();
    return {
      count: files.length,
      files: files.map((f) => ({
        filename: f.filename,
        sizeBytes: f.sizeBytes,
      })),
      note:
        files.length === 0
          ? "No pending resumes. Drop authorized JobStreet downloads into inbox/pending."
          : "Process each file independently with read_resume_text.",
    };
  },
});
