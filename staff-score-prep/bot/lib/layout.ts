import { copyFile, mkdir, readFile, access, writeFile } from "node:fs/promises";
import path from "node:path";
import { cookbookRoot, pieceDir } from "./paths.js";
import { writeJson } from "./converter.js";

export type PieceMeta = {
  songId: string;
  title: string | null;
  composer: string | null;
  keyFifths: number | null;
  sourceFilename: string;
  convertedAt: string;
  converter: string;
  reviewStatus: "converted" | "clefs-reviewed" | "chords-marked";
};

async function exists(filePath: string): Promise<boolean> {
  try {
    await access(filePath);
    return true;
  } catch {
    return false;
  }
}

export async function matchBookSongId(title: string | null): Promise<string | null> {
  if (!title) return null;
  const songsPath = path.join(cookbookRoot(), "docs", "data", "songs.json");
  if (!(await exists(songsPath))) return null;
  const data = JSON.parse(await readFile(songsPath, "utf8")) as {
    songs?: { id?: string; title?: string }[];
  };
  const hit = (data.songs ?? []).find((song) => song.title === title);
  return hit?.id ?? null;
}

export async function ensurePieceLayout(songId: string): Promise<string> {
  const dir = pieceDir(songId);
  await mkdir(path.join(dir, "source"), { recursive: true });
  await mkdir(path.join(dir, "work"), { recursive: true });
  await mkdir(path.join(dir, "review"), { recursive: true });
  return dir;
}

export async function readMeta(songId: string): Promise<PieceMeta | null> {
  const metaPath = path.join(pieceDir(songId), "meta.json");
  if (!(await exists(metaPath))) return null;
  return JSON.parse(await readFile(metaPath, "utf8")) as PieceMeta;
}

export async function writeMeta(songId: string, meta: PieceMeta): Promise<void> {
  await writeJson(path.join(pieceDir(songId), "meta.json"), meta);
}

export async function saveRawConversion(opts: {
  songId: string;
  ccmzPath: string;
  musicXml: string;
  meta: PieceMeta;
}): Promise<{
  dir: string;
  alreadyPresent: boolean;
  convertedPath: string;
  originalPath: string;
}> {
  const dir = await ensurePieceLayout(opts.songId);
  const convertedPath = path.join(dir, "source", "converted.musicxml");
  const originalPath = path.join(dir, "source", "original.ccmz");
  const convertedExists = await exists(convertedPath);
  if (!(await exists(originalPath))) {
    await copyFile(opts.ccmzPath, originalPath);
  }
  if (!convertedExists) {
    await writeFile(convertedPath, opts.musicXml, "utf8");
  }
  const metaPath = path.join(dir, "meta.json");
  if (!(await exists(metaPath))) {
    await writeMeta(opts.songId, opts.meta);
  }
  return {
    dir,
    alreadyPresent: convertedExists,
    convertedPath,
    originalPath,
  };
}

export function workPath(songId: string, name: "clefs.musicxml" | "accompaniment.musicxml"): string {
  return path.join(pieceDir(songId), "work", name);
}

export function reviewPath(songId: string, name: "clef-check.json" | "harmony.json"): string {
  return path.join(pieceDir(songId), "review", name);
}

export function sourceConvertedPath(songId: string): string {
  return path.join(pieceDir(songId), "source", "converted.musicxml");
}
