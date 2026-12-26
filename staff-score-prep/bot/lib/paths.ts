import { realpath } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const LIB_DIR = path.dirname(fileURLToPath(import.meta.url));

export const CCMZ_EXTENSIONS = [".ccmz"] as const;
export const MUSICXML_EXTENSIONS = [".musicxml", ".xml"] as const;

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

const SONG_ID = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;

export function assertSongId(songId: string): string {
  if (!SONG_ID.test(songId) || songId === "." || songId === "..") {
    throw new Error(
      `songId must match ${SONG_ID}: letters, digits, dot, underscore, hyphen`,
    );
  }
  return songId;
}

export function pieceDir(songId: string): string {
  return path.join(piecesRoot(), assertSongId(songId));
}

function isInsideRoot(root: string, candidate: string): boolean {
  const relative = path.relative(root, candidate);
  return relative === "" || (!relative.startsWith("..") && !path.isAbsolute(relative));
}

function hasAllowedExtension(filePath: string, extensions: readonly string[]): boolean {
  const lower = filePath.toLowerCase();
  return extensions.some((ext) => lower.endsWith(ext));
}

async function workspaceRealRoot(): Promise<string> {
  return realpath(cookbookRoot());
}

export async function resolveWorkspaceFile(
  inputPath: string,
  extensions: readonly string[],
): Promise<string> {
  if (!inputPath.trim()) {
    throw new Error("Path is required");
  }
  const resolved = path.isAbsolute(inputPath)
    ? path.resolve(inputPath)
    : path.resolve(cookbookRoot(), inputPath);
  if (!hasAllowedExtension(resolved, extensions)) {
    throw new Error(`Path must end with ${extensions.join(" or ")}`);
  }

  const root = await workspaceRealRoot();
  let real: string;
  try {
    real = await realpath(resolved);
  } catch {
    const parent = path.dirname(resolved);
    let parentReal = parent;
    try {
      parentReal = await realpath(parent);
    } catch {
      parentReal = path.resolve(parent);
    }
    if (!isInsideRoot(root, parentReal) || !isInsideRoot(root, resolved)) {
      throw new Error("Path is outside the cookbook workspace");
    }
    throw new Error("File not found");
  }

  if (!isInsideRoot(root, real)) {
    throw new Error("Path is outside the cookbook workspace");
  }
  if (!hasAllowedExtension(real, extensions)) {
    throw new Error(`Path must end with ${extensions.join(" or ")}`);
  }
  return real;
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
  if (opts.bookSongId) return assertSongId(opts.bookSongId);
  const base = path.basename(opts.filePath).replace(/\.ccmz$/i, "");
  const digits = base.match(/^(\d{3,})/);
  if (digits) return digits[1]!;
  const fromTitle = opts.title ? slugifyTitle(opts.title) : "";
  if (fromTitle) return fromTitle;
  const fromBase = slugifyTitle(base.replace(/\s*\(\d+\)\s*$/, ""));
  return fromBase || "untitled-score";
}
