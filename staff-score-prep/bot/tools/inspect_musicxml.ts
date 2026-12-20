import { readFile } from "node:fs/promises";
import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";
import { inspectMusicXml } from "../lib/musicxml.js";
import { sourceConvertedPath, workPath } from "../lib/layout.js";
import { resolveUserPath } from "../lib/paths.js";

export default defineTool({
  description:
    "Parse a MusicXML score for parts, staves, clefs, octave shifts, lyrics, existing harmony, and per-staff pitch ranges. Use after conversion and again after edits. ledgerRisk flags possible unreadable ranges; it does not decide a correction.",
  effect: "read",
  inputSchema: z.object({
    path: z
      .string()
      .optional()
      .describe("MusicXML path. Omit when songId is given."),
    songId: z.string().optional().describe("Piece folder under docs/staff-scores/pieces"),
    stage: z
      .enum(["source", "clefs", "accompaniment"])
      .optional()
      .describe("Which saved file to read when songId is set. Default source."),
  }),
  async execute({ path: inputPath, songId, stage }) {
    let filePath = inputPath ? resolveUserPath(inputPath) : "";
    if (!filePath && songId) {
      if (stage === "clefs") filePath = workPath(songId, "clefs.musicxml");
      else if (stage === "accompaniment") filePath = workPath(songId, "accompaniment.musicxml");
      else filePath = sourceConvertedPath(songId);
    }
    if (!filePath) {
      return { ok: false as const, error: "Provide path or songId" };
    }
    try {
      const xml = await readFile(filePath, "utf8");
      return { ok: true as const, path: filePath, ...inspectMusicXml(xml) };
    } catch (error) {
      return {
        ok: false as const,
        path: filePath,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  },
});
