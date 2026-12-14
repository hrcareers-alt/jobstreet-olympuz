import fs from "node:fs/promises";
import path from "node:path";
import mammoth from "mammoth";
import { PDFParse } from "pdf-parse";

const SUPPORTED = new Set([".pdf", ".docx", ".doc", ".txt", ".md", ".rtf"]);

export function isSupportedResume(filename: string): boolean {
  return SUPPORTED.has(path.extname(filename).toLowerCase());
}

export async function extractResumeText(filePath: string): Promise<string> {
  const ext = path.extname(filePath).toLowerCase();
  const buffer = await fs.readFile(filePath);

  if (ext === ".txt" || ext === ".md" || ext === ".rtf") {
    return buffer.toString("utf8").trim();
  }

  if (ext === ".docx" || ext === ".doc") {
    const result = await mammoth.extractRawText({ buffer });
    return (result.value || "").trim();
  }

  if (ext === ".pdf") {
    const parser = new PDFParse({ data: buffer });
    try {
      const result = await parser.getText();
      const text =
        typeof result === "string"
          ? result
          : (result as { text?: string }).text || "";
      return text.trim();
    } finally {
      await parser.destroy().catch(() => undefined);
    }
  }

  throw new Error(`Unsupported resume type: ${ext || "(none)"}`);
}
