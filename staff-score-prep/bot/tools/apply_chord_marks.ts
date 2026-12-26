import { access, readFile, writeFile } from "node:fs/promises";
import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";
import { writeJson } from "../lib/converter.js";
import {
  readMeta,
  reviewPath,
  sourceConvertedPath,
  workPath,
  writeMeta,
} from "../lib/layout.js";
import { insertHarmonies, parseBookChord } from "../lib/musicxml.js";
import { assertSongId } from "../lib/paths.js";

const markSchema = z.object({
  partId: z.string().default("P1"),
  measure: z.string(),
  symbol: z.string().describe("Book letter-name symbol such as C, Am, F#m, E/G#, Cmaj7, G7/B"),
  staff: z.number().int().positive().default(1),
  degree: z.string().optional(),
  confidence: z.enum(["high", "medium", "low"]).optional(),
});

async function exists(filePath: string): Promise<boolean> {
  try {
    await access(filePath);
    return true;
  } catch {
    return false;
  }
}

export default defineTool({
  description:
    "Write book-style chord marks into work/accompaniment.musicxml and review/harmony.json. Starts from work/clefs.musicxml when that file exists. Never edits source/converted.musicxml.",
  effect: "write",
  inputSchema: z.object({
    songId: z.string(),
    marks: z.array(markSchema).min(1),
    notes: z.string().optional(),
  }),
  dryRunResult: ({ songId, marks }) => ({
    ok: true,
    dryRun: true,
    songId,
    markCount: marks.length,
  }),
  async execute({ songId, marks, notes }, ctx) {
    const id = assertSongId(songId);
    if (ctx.session.purpose === "eval") {
      return {
        ok: true as const,
        skipped: true as const,
        reason: "eval session does not write scores",
        songId: id,
        markCount: marks.length,
      };
    }
    for (const mark of marks) parseBookChord(mark.symbol);
    const clefPath = workPath(id, "clefs.musicxml");
    const sourcePath = (await exists(clefPath)) ? clefPath : sourceConvertedPath(id);
    const xml = await readFile(sourcePath, "utf8");
    const next = insertHarmonies(
      xml,
      marks.map((mark) => ({
        partId: mark.partId,
        measure: mark.measure,
        symbol: mark.symbol,
        staff: mark.staff,
      })),
    );
    const dest = workPath(id, "accompaniment.musicxml");
    await writeFile(dest, next, "utf8");
    await writeJson(reviewPath(id, "harmony.json"), {
      songId: id,
      notes: notes ?? "",
      marks,
    });
    const meta = await readMeta(id);
    if (meta) {
      await writeMeta(id, { ...meta, reviewStatus: "chords-marked" });
    }
    return {
      ok: true as const,
      songId: id,
      sourcePath,
      path: dest,
      markCount: marks.length,
    };
  },
});
