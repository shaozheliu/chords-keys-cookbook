import { randomUUID } from "node:crypto";
import { spawn } from "node:child_process";
import { mkdir, access, writeFile, readFile, rm, stat, rename } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { agentRoot } from "./paths.js";

const CONVERTER_REPO = "https://github.com/bszapp/ccmz-to-midi.git";
// Pin the branch-2 HEAD used when this agent was scaffolded.
export const CONVERTER_COMMIT = "018ad2ad57639962ae48cf5e7d341525559b2a0e";
const SETUP_LOCK_WAIT_MS = 180_000;
const OWNERLESS_LOCK_STALE_MS = 60_000;

function defaultConverterCacheDir(): string {
  return path.join(os.homedir(), ".cache", "staff-score-prep", "ccmz-to-midi");
}

export function converterCacheDir(): string {
  return path.resolve(process.env.CCMZ_CONVERTER_DIR ?? defaultConverterCacheDir());
}

function isManagedCache(dir: string): boolean {
  return !process.env.CCMZ_CONVERTER_DIR && path.resolve(dir) === path.resolve(defaultConverterCacheDir());
}

function converterLockDir(dir: string): string {
  const resolved = path.resolve(dir);
  return path.join(path.dirname(resolved), `${path.basename(resolved)}.setup.lock`);
}

function run(
  command: string,
  args: string[],
  cwd: string,
): Promise<{ code: number; stdout: string; stderr: string }> {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, { cwd, stdio: ["ignore", "pipe", "pipe"] });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (chunk) => {
      stdout += String(chunk);
    });
    child.stderr.on("data", (chunk) => {
      stderr += String(chunk);
    });
    child.on("error", reject);
    child.on("close", (code) => {
      resolve({ code: code ?? 1, stdout, stderr });
    });
  });
}

async function exists(filePath: string): Promise<boolean> {
  try {
    await access(filePath);
    return true;
  } catch {
    return false;
  }
}

function pidAlive(pid: number): boolean {
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}

async function sleep(ms: number): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, ms));
}

type LockOwner = {
  pid: number;
  token: string;
};

async function readLockOwner(lockDir: string): Promise<LockOwner | null> {
  try {
    const parsed = JSON.parse(await readFile(path.join(lockDir, "owner.json"), "utf8")) as {
      pid?: unknown;
      token?: unknown;
    };
    const pid = Number(parsed.pid);
    if (!Number.isInteger(pid) || pid <= 0 || typeof parsed.token !== "string" || !parsed.token) {
      return null;
    }
    return { pid, token: parsed.token };
  } catch {
    return null;
  }
}

async function lockAgeMs(lockDir: string): Promise<number | null> {
  try {
    const info = await stat(lockDir);
    return Date.now() - info.mtimeMs;
  } catch {
    return null;
  }
}

async function lockIsStale(lockDir: string): Promise<{ stale: boolean; token: string | null }> {
  const owner = await readLockOwner(lockDir);
  if (owner) return { stale: !pidAlive(owner.pid), token: owner.token };
  const age = await lockAgeMs(lockDir);
  return { stale: age !== null && age > OWNERLESS_LOCK_STALE_MS, token: null };
}

async function moveLockAside(lockDir: string, suffix: string): Promise<string | null> {
  const moved = `${lockDir}.${suffix}`;
  try {
    await rename(lockDir, moved);
    return moved;
  } catch {
    return null;
  }
}

async function restoreMovedLock(moved: string, lockDir: string): Promise<void> {
  try {
    await rename(moved, lockDir);
  } catch {
    // Another waiter already created a new lock. Leave the moved live lock
    // in place rather than deleting a holder that still thinks it owns setup.
  }
}

async function stealStaleLock(lockDir: string, expectedToken: string | null): Promise<void> {
  const current = await readLockOwner(lockDir);
  if (expectedToken !== null) {
    if (!current || current.token !== expectedToken || pidAlive(current.pid)) return;
  } else if (current || !(await lockIsStale(lockDir)).stale) {
    return;
  }
  const stolen = await moveLockAside(lockDir, `stale.${randomUUID()}`);
  if (!stolen) return;
  const movedOwner = await readLockOwner(stolen);
  if (expectedToken !== null) {
    if (!movedOwner || movedOwner.token !== expectedToken || pidAlive(movedOwner.pid)) {
      await restoreMovedLock(stolen, lockDir);
      return;
    }
  } else {
    const age = await lockAgeMs(stolen);
    if (movedOwner || age === null || age <= OWNERLESS_LOCK_STALE_MS) {
      await restoreMovedLock(stolen, lockDir);
      return;
    }
  }
  await rm(stolen, { recursive: true, force: true });
}

async function releaseConverterLock(lockDir: string, token: string): Promise<void> {
  const owner = await readLockOwner(lockDir);
  if (!owner || owner.token !== token) return;
  const released = await moveLockAside(lockDir, `release.${token}`);
  if (!released) return;
  const movedOwner = await readLockOwner(released);
  if (movedOwner?.token !== token) {
    await restoreMovedLock(released, lockDir);
    return;
  }
  await rm(released, { recursive: true, force: true });
}

async function tryAcquireLock(lockDir: string, token: string): Promise<boolean> {
  const staging = `${lockDir}.acquire.${token}`;
  await mkdir(staging);
  try {
    await writeFile(
      path.join(staging, "owner.json"),
      `${JSON.stringify({ pid: process.pid, token })}\n`,
      "utf8",
    );
    await rename(staging, lockDir);
    return true;
  } catch (error) {
    await rm(staging, { recursive: true, force: true });
    if (await exists(lockDir)) return false;
    throw error;
  }
}

async function withConverterLock<T>(dir: string, fn: () => Promise<T>): Promise<T> {
  const lockDir = converterLockDir(dir);
  await mkdir(path.dirname(lockDir), { recursive: true });
  const token = randomUUID();
  const started = Date.now();
  while (true) {
    if (await tryAcquireLock(lockDir, token)) break;
    const state = await lockIsStale(lockDir);
    if (state.stale) {
      await stealStaleLock(lockDir, state.token);
      continue;
    }
    if (Date.now() - started > SETUP_LOCK_WAIT_MS) {
      throw new Error(`Timed out waiting for converter setup lock ${lockDir}`);
    }
    await sleep(150);
  }
  try {
    return await fn();
  } finally {
    await releaseConverterLock(lockDir, token);
  }
}

async function checkoutCommit(dir: string): Promise<string | null> {
  if (!(await exists(path.join(dir, ".git")))) return null;
  const result = await run("git", ["rev-parse", "HEAD"], dir);
  if (result.code !== 0) return null;
  return result.stdout.trim();
}

async function checkoutReady(dir: string): Promise<boolean> {
  const marker = path.join(dir, "src", "ccxml", "app.ts");
  const lockfile = path.join(dir, "package-lock.json");
  const sha = await checkoutCommit(dir);
  return (await exists(marker)) && (await exists(lockfile)) && sha === CONVERTER_COMMIT;
}

async function clonePinnedConverter(dir: string, replace: boolean): Promise<void> {
  if (replace) {
    await rm(dir, { recursive: true, force: true });
  } else if (await exists(dir)) {
    throw new Error(`Converter directory already exists: ${dir}`);
  }
  try {
    await mkdir(dir, { recursive: true });
    const init = await run("git", ["init"], dir);
    if (init.code !== 0) {
      throw new Error(`Failed to init converter cache: ${init.stderr || init.stdout}`);
    }
    const remote = await run("git", ["remote", "add", "origin", CONVERTER_REPO], dir);
    if (remote.code !== 0) {
      throw new Error(`Failed to add converter remote: ${remote.stderr || remote.stdout}`);
    }
    const fetched = await run(
      "git",
      ["fetch", "--depth", "1", "origin", CONVERTER_COMMIT],
      dir,
    );
    if (fetched.code !== 0) {
      throw new Error(
        `Failed to fetch pinned ccmz-to-midi commit: ${fetched.stderr || fetched.stdout}`,
      );
    }
    const checkedOut = await run("git", ["checkout", "--detach", "FETCH_HEAD"], dir);
    if (checkedOut.code !== 0) {
      throw new Error(
        `Failed to checkout pinned converter commit: ${checkedOut.stderr || checkedOut.stdout}`,
      );
    }
    const sha = await checkoutCommit(dir);
    if (sha !== CONVERTER_COMMIT) {
      throw new Error(
        `Converter checkout ${sha ?? "unknown"} does not match pin ${CONVERTER_COMMIT}`,
      );
    }
  } catch (error) {
    await rm(dir, { recursive: true, force: true });
    throw error;
  }
}

async function installConverterDeps(dir: string): Promise<void> {
  const lockfile = path.join(dir, "package-lock.json");
  if (!(await exists(lockfile))) {
    throw new Error("Pinned converter checkout is missing package-lock.json");
  }
  const jszip = path.join(dir, "node_modules", "jszip");
  const xmlbuilder = path.join(dir, "node_modules", "xmlbuilder2");
  const stamp = path.join(dir, "node_modules", ".staff-score-prep-install");
  const installedPin = (await exists(stamp)) ? (await readFile(stamp, "utf8")).trim() : "";
  if ((await exists(jszip)) && (await exists(xmlbuilder)) && installedPin === CONVERTER_COMMIT) {
    return;
  }
  // Runtime conversion needs jszip and xmlbuilder2 only. Skip lifecycle
  // scripts so a compromised postinstall cannot run on the host.
  // Prefer npm ci. The pinned upstream lockfile is out of sync with
  // package.json, so fall back to npm install, which still reads that lockfile.
  let installed = await run(
    "npm",
    ["ci", "--omit=dev", "--ignore-scripts", "--no-fund", "--no-audit"],
    dir,
  );
  if (installed.code !== 0) {
    installed = await run(
      "npm",
      ["install", "--omit=dev", "--ignore-scripts", "--no-fund", "--no-audit"],
      dir,
    );
  }
  if (installed.code !== 0) {
    throw new Error(
      `Failed to install converter dependencies: ${installed.stderr || installed.stdout}`,
    );
  }
  await writeFile(stamp, `${CONVERTER_COMMIT}\n`, "utf8");
}

export async function ensureConverter(): Promise<string> {
  const dir = converterCacheDir();
  return withConverterLock(dir, async () => {
    if (!(await checkoutReady(dir))) {
      if (isManagedCache(dir)) {
        await mkdir(path.dirname(dir), { recursive: true });
        await clonePinnedConverter(dir, true);
      } else if (!(await exists(dir))) {
        await mkdir(path.dirname(dir), { recursive: true });
        await clonePinnedConverter(dir, false);
      } else {
        throw new Error(
          `CCMZ_CONVERTER_DIR ${dir} is not a complete pinned ccmz-to-midi checkout at ${CONVERTER_COMMIT}. Refusing to delete a configured directory.`,
        );
      }
    }
    await installConverterDeps(dir);
    return dir;
  });
}

export async function convertCcmzToMusicXml(
  ccmzPath: string,
  outputPath: string,
): Promise<{ title: string | null; bytes: number; logs: string[] }> {
  const converterDir = await ensureConverter();
  const runner = path.join(agentRoot(), "bot", "lib", "convert-runner.ts");
  const tsxBin = path.join(agentRoot(), "node_modules", ".bin", "tsx");
  const resultPath = `${outputPath}.result.json`;
  const result = await run(
    tsxBin,
    [runner, ccmzPath, outputPath, converterDir, resultPath],
    converterDir,
  );
  if (result.code !== 0) {
    throw new Error(
      `CCMZ to MusicXML conversion failed: ${result.stderr || result.stdout}`,
    );
  }
  const parsed = JSON.parse(await readFile(resultPath, "utf8")) as {
    title: string | null;
    bytes: number;
    logs: string[];
  };
  return parsed;
}

export async function writeJson(filePath: string, value: unknown): Promise<void> {
  await mkdir(path.dirname(filePath), { recursive: true });
  await writeFile(filePath, `${JSON.stringify(value, null, 2)}\n`, "utf8");
}
