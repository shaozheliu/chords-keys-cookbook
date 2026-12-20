import path from "node:path";
import { fileURLToPath } from "node:url";

const LIB_DIR = path.dirname(fileURLToPath(import.meta.url));

export function agentRoot(): string {
  return path.resolve(LIB_DIR, "../..");
}

export function cookbookRoot(): string {
  const fromEnv = process.env.CHORDS_KEYS_COOKBOOK_ROOT;
  if (fromEnv && fromEnv.trim()) return path.resolve(fromEnv);
  return path.resolve(agentRoot(), "..");
}

export function piecesRoot(): string {
  return path.join(cookbookRoot(), "docs", "staff-scores", "pieces");
}

export function pieceDir(songId: string): string {
  return path.join(piecesRoot(), songId);
}

export function resolveUserPath(inputPath: string): string {
  if (path.isAbsolute(inputPath)) return path.resolve(inputPath);
  return path.resolve(cookbookRoot(), inputPath);
}

const SONG_ID = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;

export function assertSongId(songId: string): string {
  if (!SONG_ID.test(songId)) {
    throw new Error(
      `songId must match ${SONG_ID}: letters, digits, dot, underscore, hyphen`,
    );
  }
  return songId;
}

export function slugifyTitle(title: string): string {
  const ascii = title
    .normalize("NFKD")
    .replace(/[^\w\s-]/g, "")
    .trim()
    .toLowerCase()
    .replace(/[\s_]+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "");
  return ascii;
}

export function suggestSongId(opts: {
  filePath: string;
  title?: string;
  bookSongId?: string;
}): string {
  if (opts.bookSongId) return opts.bookSongId;
  const base = path.basename(opts.filePath).replace(/\.ccmz$/i, "");
  const digits = base.match(/^(\d{3,})/);
  if (digits) return digits[1]!;
  const fromTitle = opts.title ? slugifyTitle(opts.title) : "";
  if (fromTitle) return fromTitle;
  const fromBase = slugifyTitle(base.replace(/\s*\(\d+\)\s*$/, ""));
  return fromBase || "untitled-score";
}
