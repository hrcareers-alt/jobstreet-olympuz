import { defineEval, includes } from "@grok/agent-sdk/evals";

export default defineEval({
  tags: ["smoke"],
  description:
    "Agent lists pending resumes and does not invent a JobStreet shortlist success.",
  async test(t) {
    await t.send(
      "List any pending resumes. Do not claim you moved anyone to JobStreet shortlist.",
    );
    t.succeeded();
    t.calledTool("list_pending_resumes");
    t.notCalledTool("echo");
    t.check(
      t.reply,
      includes(/unable to move to shortlist|no pending|pending resume|0/i),
    );
  },
});
