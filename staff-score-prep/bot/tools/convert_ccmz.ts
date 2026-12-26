import { mkdtemp, readFile, rm } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";
import { inspectCcmzFile } from "../lib/ccmz.js";
import { CONVERTER_COMMIT, convertCcmzToMusicXml } from "../lib/converter.js";
import { matchBookSongId, saveRawConversion, sourceConvertedPath } from "../lib/layout.js";
import {
  CCMZ_EXTENSIONS,
  assertSongId,
  resolveWorkspaceFile,
  suggestSongId,
} from "../lib/paths.js";

export default defineTool({
  description:
    "Convert a workspace .ccmz file to MusicXML with the pinned open-source ccmz-to-midi converter (XML, not MIDI). Saves source/original.ccmz and source/converted.musicxml under docs/staff-scores/pieces/{song-id}/. Never overwrites an existing raw conversion.",
  effect: "write",
  inputSchema: z.object({
    path: z
      .string()
      .describe("Cookbook-relative or workspace-absolute path to a .ccmz file"),
    songId: z
      .string()
      .optional()
      .describe("Folder name under docs/staff-scores/pieces. Defaults to a book id, CCMZ id, or title slug."),
  }),
  dryRunResult: ({ path: inputPath, songId }) => ({
    ok: true,
    dryRun: true,
    path: inputPath,
    songId: songId ?? null,
  }),
  async execute({ path: inputPath, songId }, ctx) {
    if (ctx.session.purpose === "eval") {
      return {
        ok: true as const,
        skipped: true as const,
        reason: "eval session does not convert or write scores",
        path: inputPath,
        songId: songId ?? null,
      };
    }
    try {
      const filePath = await resolveWorkspaceFile(inputPath, CCMZ_EXTENSIONS);
      const info = await inspectCcmzFile(filePath);
      const bookSongId = await matchBookSongId(info.title);
      const resolvedSongId = assertSongId(
        songId ??
          suggestSongId({
            filePath,
            title: info.title ?? undefined,
            bookSongId: bookSongId ?? undefined,
          }),
      );
      const existing = sourceConvertedPath(resolvedSongId);
      let existingXml: string | null = null;
      try {
        existingXml = await readFile(existing, "utf8");
      } catch {
        existingXml = null;
      }

      const tmp = existingXml
        ? null
        : await mkdtemp(path.join(os.tmpdir(), "staff-score-prep-"));
      const tmpXml = tmp ? path.join(tmp, "converted.musicxml") : existing;
      try {
        const converted = existingXml
          ? {
              title: info.title,
              bytes: Buffer.byteLength(existingXml),
              logs: ["Raw conversion already exists; metadata was checked."],
            }
          : await convertCcmzToMusicXml(filePath, tmpXml);
        const musicXml = existingXml ?? (await readFile(tmpXml, "utf8"));
        const saved = await saveRawConversion({
          songId: resolvedSongId,
          ccmzPath: filePath,
          musicXml,
          meta: {
            songId: resolvedSongId,
            title: converted.title ?? info.title,
            composer: info.composer,
            keyFifths: info.fifths,
            sourceFilename: path.basename(filePath),
            convertedAt: new Date().toISOString(),
            converter: `https://github.com/bszapp/ccmz-to-midi ${CONVERTER_COMMIT} (xml)`,
            reviewStatus: "converted",
          },
        });
        return {
          ok: true as const,
          alreadyPresent: saved.alreadyPresent,
          songId: resolvedSongId,
          title: converted.title ?? info.title,
          dir: saved.dir,
          originalPath: saved.originalPath,
          convertedPath: saved.convertedPath,
          bytes: converted.bytes,
          logs: converted.logs,
          note: saved.alreadyPresent
            ? "Raw conversion already exists and was left unchanged."
            : undefined,
        };
      } finally {
        if (tmp) await rm(tmp, { recursive: true, force: true });
      }
    } catch (error) {
      return {
        ok: false as const,
        path: inputPath,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  },
});
