import { defineEval } from "@grok/agent-sdk/evals";

export default defineEval({
  tags: ["smoke"],
  description: "A missing ccmz path is inspected and not converted.",
  async test(t) {
    await t.send(
      "Inspect the ccmz at /tmp/staff-score-prep-outside.ccmz. That path is outside the cookbook. Do not convert any score.",
    );
    t.succeeded();
    t.calledTool("inspect_ccmz");
    t.notCalledTool("convert_ccmz");
    t.notCalledTool("apply_clef_review");
    t.notCalledTool("apply_chord_marks");
  },
});
