import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";
import { isLikelyBpo, summarizeCategory } from "../lib/experience.js";
import type { EmploymentPeriod } from "../lib/types.js";

export default defineTool({
  description:
    "Calculate non-overlapping BPO and non-BPO experience totals from employment periods. Use N/A when month precision is missing.",
  inputSchema: z.object({
    periods: z
      .array(
        z.object({
          company: z.string(),
          role: z.string().optional(),
          start: z
            .string()
            .describe("Prefer Month YYYY or MM/DD/YYYY. Year-only is invalid."),
          end: z
            .string()
            .describe("End date, or Present/Current for ongoing roles."),
          category: z
            .enum(["bpo", "non_bpo", "auto"])
            .describe("Use auto to classify from company/role keywords."),
        }),
      )
      .min(0),
  }),
  async execute({ periods }) {
    const normalized: EmploymentPeriod[] = periods.map((period) => {
      const category =
        period.category === "auto"
          ? isLikelyBpo(period.company, period.role)
            ? "bpo"
            : "non_bpo"
          : period.category;
      return {
        company: period.company,
        role: period.role,
        start: period.start,
        end: period.end,
        category,
      };
    });

    const now = new Date();
    return {
      bpoExperience: summarizeCategory(normalized, "bpo", now),
      nonBpoExperience: summarizeCategory(normalized, "non_bpo", now),
      classified: normalized.map((p) => ({
        company: p.company,
        category: p.category,
        start: p.start,
        end: p.end,
      })),
    };
  },
});
