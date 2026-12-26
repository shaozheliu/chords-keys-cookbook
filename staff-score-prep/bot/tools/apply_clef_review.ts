import { access, readFile, rm, writeFile } from "node:fs/promises";
import path from "node:path";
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
import { assertSongId, pieceDir } from "../lib/paths.js";

const changeSchema = z.object({
  partId: z.string(),
  staff: z.number().int().positive(),
  sign: z.enum(["G", "F", "C"]),
  line: z.number().int().positive(),
  measure: z.string().optional(),
});

async function exists(filePath: string): Promise<boolean> {
  try {
    await access(filePath);
    return true;
  } catch {
    return false;
  }
}

async function readIfExists(filePath: string): Promise<string | null> {
  try {
    return await readFile(filePath, "utf8");
  } catch {
    return null;
  }
}

async function restoreFile(filePath: string, content: string | null): Promise<void> {
  await rm(filePath, { recursive: true, force: true });
  if (content === null) return;
  await writeFile(filePath, content, "utf8");
}

export default defineTool({
  description:
    "Copy source/converted.musicxml to work/clefs.musicxml and apply only the clef corrections the reviewer judged necessary. Writes review/clef-check.json. Invalidates work/accompaniment.musicxml when clefs change. Never edits the raw conversion.",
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
    const dest = workPath(id, "clefs.musicxml");
    const accompaniment = workPath(id, "accompaniment.musicxml");
    const harmony = reviewPath(id, "harmony.json");
    const clefCheck = reviewPath(id, "clef-check.json");
    const metaPath = path.join(pieceDir(id), "meta.json");
    let snapshots: {
      dest: string | null;
      accompaniment: string | null;
      harmony: string | null;
      clefCheck: string | null;
      meta: string | null;
    } | null = null;
    try {
      const source = await readFile(sourceConvertedPath(id), "utf8");
      const clefsChanged = !(readable || changes.length === 0);
      const existingClefs = await readIfExists(dest);
      const next = clefsChanged
        ? applyClefChanges(source, changes)
        : (existingClefs ?? source);
      snapshots = {
        dest: existingClefs,
        accompaniment: await readIfExists(accompaniment),
        harmony: await readIfExists(harmony),
        clefCheck: await readIfExists(clefCheck),
        meta: await readIfExists(metaPath),
      };
      await writeFile(dest, next, "utf8");
      let invalidatedAccompaniment = false;
      if (clefsChanged) {
        if (await exists(accompaniment)) {
          await rm(accompaniment, { force: true });
          invalidatedAccompaniment = true;
        }
        if (await exists(harmony)) {
          await rm(harmony, { force: true });
        }
      }
      const inspection = inspectMusicXml(next);
      await writeJson(clefCheck, {
        songId: id,
        readable,
        notes,
        changes,
        inspection,
        invalidatedAccompaniment,
      });
      const meta = await readMeta(id);
      if (meta) {
        const reviewStatus =
          !clefsChanged && meta.reviewStatus === "chords-marked"
            ? "chords-marked"
            : "clefs-reviewed";
        await writeMeta(id, { ...meta, reviewStatus });
      }
      return {
        ok: true as const,
        songId: id,
        path: dest,
        changeCount: changes.length,
        flags: inspection.flags,
        invalidatedAccompaniment,
      };
    } catch (error) {
      if (snapshots) {
        try {
          await restoreFile(dest, snapshots.dest);
          await restoreFile(accompaniment, snapshots.accompaniment);
          await restoreFile(harmony, snapshots.harmony);
          await restoreFile(clefCheck, snapshots.clefCheck);
          await restoreFile(metaPath, snapshots.meta);
        } catch (restoreError) {
          const original = error instanceof Error ? error.message : String(error);
          const restore =
            restoreError instanceof Error ? restoreError.message : String(restoreError);
          return {
            ok: false as const,
            songId: id,
            error: `${original}; failed to restore previous score files: ${restore}`,
          };
        }
      }
      return {
        ok: false as const,
        songId: id,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  },
});
