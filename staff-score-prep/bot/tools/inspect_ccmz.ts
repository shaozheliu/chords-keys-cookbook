import { access } from "node:fs/promises";
import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";
import { inspectCcmzFile } from "../lib/ccmz.js";
import { matchBookSongId } from "../lib/layout.js";
import { resolveUserPath, suggestSongId } from "../lib/paths.js";

export default defineTool({
  description:
    "Inspect a local .ccmz file: wrapper type, title, parts, staves, and a suggested song id. Call this before conversion. Does not convert or write files.",
  effect: "read",
  inputSchema: z.object({
    path: z.string().describe("Absolute or cookbook-relative path to a .ccmz file"),
  }),
  async execute({ path: inputPath }) {
    const filePath = resolveUserPath(inputPath);
    try {
      await access(filePath);
    } catch {
      return {
        ok: false as const,
        path: filePath,
        error: "File not found",
      };
    }
    if (!filePath.toLowerCase().endsWith(".ccmz")) {
      return {
        ok: false as const,
        path: filePath,
        error: "Path must end with .ccmz",
      };
    }
    try {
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
        path: filePath,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  },
});
