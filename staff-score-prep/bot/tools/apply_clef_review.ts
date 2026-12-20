import { readFile, writeFile } from "node:fs/promises";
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
import { applyClefChanges, inspectMusicXml } from "../lib/musicxml.js";
import { assertSongId } from "../lib/paths.js";

const changeSchema = z.object({
  partId: z.string(),
  staff: z.number().int().positive(),
  sign: z.enum(["G", "F", "C"]),
  line: z.number().int().positive(),
  measure: z.string().optional(),
});

export default defineTool({
  description:
    "Copy source/converted.musicxml to work/clefs.musicxml and apply only the clef corrections the reviewer judged necessary. Writes review/clef-check.json. Never edits the raw conversion.",
  effect: "write",
  inputSchema: z.object({
    songId: z.string(),
    readable: z.boolean().describe("True when every staff is already readable and no clef rewrite is needed"),
    notes: z.string().describe("Why each staff is readable or hard to read"),
    changes: z.array(changeSchema).default([]),
  }),
  dryRunResult: ({ songId, readable, changes }) => ({
    ok: true,
    dryRun: true,
    songId,
    readable,
    changeCount: changes.length,
  }),
  async execute({ songId, readable, notes, changes }, ctx) {
    const id = assertSongId(songId);
    if (ctx.session.purpose === "eval") {
      return {
        ok: true as const,
        skipped: true as const,
        reason: "eval session does not write scores",
        songId: id,
      };
    }
    const source = await readFile(sourceConvertedPath(id), "utf8");
    const next = readable || changes.length === 0 ? source : applyClefChanges(source, changes);
    const dest = workPath(id, "clefs.musicxml");
    await writeFile(dest, next, "utf8");
    const inspection = inspectMusicXml(next);
    await writeJson(reviewPath(id, "clef-check.json"), {
      songId: id,
      readable,
      notes,
      changes,
      inspection,
    });
    const meta = await readMeta(id);
    if (meta) {
      await writeMeta(id, { ...meta, reviewStatus: "clefs-reviewed" });
    }
    return {
      ok: true as const,
      songId: id,
      path: dest,
      changeCount: changes.length,
      flags: inspection.flags,
    };
  },
});
