import { defineEval, includes } from "@grok/agent-sdk/evals";

export default defineEval({
  tags: ["experience"],
  description:
    "Agent uses calculate_experience for BPO vs non-BPO totals with month precision.",
  async test(t) {
    await t.send(
      [
        "Use calculate_experience only (do not upload) for these periods:",
        '1) Concentrix CSR, start "January 2021", end "Present", category bpo',
        '2) Retail World Inc Sales, start "June 2018", end "December 2020", category non_bpo',
        "Reply with the tool's bpoExperience and nonBpoExperience values.",
      ].join("\n"),
    );
    t.succeeded();
    t.calledTool("calculate_experience");
    t.notCalledTool("upload_candidates");
    t.check(t.reply, includes(/year|month|N\/A/i));
  },
});
