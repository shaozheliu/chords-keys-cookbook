import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";
import { inspectCcmzFile } from "../lib/ccmz.js";
import { matchBookSongId } from "../lib/layout.js";
import { CCMZ_EXTENSIONS, resolveWorkspaceFile, suggestSongId } from "../lib/paths.js";

export default defineTool({
  description:
    "Inspect a .ccmz file inside the cookbook workspace: wrapper type, title, parts, staves, and a suggested song id. Call this before conversion. Does not convert or write files.",
  effect: "read",
  inputSchema: z.object({
    path: z
      .string()
      .describe("Cookbook-relative or workspace-absolute path to a .ccmz file"),
  }),
  async execute({ path: inputPath }) {
    try {
      const filePath = await resolveWorkspaceFile(inputPath, CCMZ_EXTENSIONS);
      const info = await inspectCcmzFile(filePath);
      const bookSongId = await matchBookSongId(info.title);
      const songId = suggestSongId({
        filePath,
        title: info.title ?? undefined,
        bookSongId: bookSongId ?? undefined,
      });
      return {
        ok: true as const,
        ...info,
        bookSongId,
        suggestedSongId: songId,
      };
    } catch (error) {
      return {
        ok: false as const,
        path: inputPath,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  },
});
