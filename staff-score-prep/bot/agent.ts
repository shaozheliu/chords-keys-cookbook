import { defineAgent } from "@grok/agent-sdk";
import { cookbookRoot } from "./lib/paths.js";

export default defineAgent({
  name: "staff-score-prep",
  description:
    "Chat assistant that prepares high-quality piano accompaniment scores from local CCMZ files.",
  model: {
    id: "grok-4.7",
    params: [{ id: "reasoning_effort", value: "high" }],
  },
  local: {
    workspaceDir: cookbookRoot(),
  },
});
