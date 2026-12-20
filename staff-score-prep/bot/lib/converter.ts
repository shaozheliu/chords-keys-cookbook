import { spawn } from "node:child_process";
import { mkdir, access, writeFile, readFile, rm, stat } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { agentRoot } from "./paths.js";

const CONVERTER_REPO = "https://github.com/bszapp/ccmz-to-midi.git";
// Pin the branch-2 HEAD used when this agent was scaffolded.
export const CONVERTER_COMMIT = "018ad2ad57639962ae48cf5e7d341525559b2a0e";
const SETUP_LOCK_WAIT_MS = 180_000;

function defaultConverterCacheDir(): string {
  return path.join(os.homedir(), ".cache", "staff-score-prep", "ccmz-to-midi");
}

export function converterCacheDir(): string {
  return process.env.CCMZ_CONVERTER_DIR ?? defaultConverterCacheDir();
}

function isManagedCache(dir: string): boolean {
  return !process.env.CCMZ_CONVERTER_DIR && path.resolve(dir) === path.resolve(defaultConverterCacheDir());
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

async function lockIsStale(lockDir: string): Promise<boolean> {
  try {
    const pidText = (await readFile(path.join(lockDir, "pid"), "utf8")).trim();
    const pid = Number(pidText);
    if (Number.isInteger(pid) && pid > 0) return !pidAlive(pid);
    const info = await stat(lockDir);
    return Date.now() - info.mtimeMs > 10_000;
  } catch {
    try {
      const info = await stat(lockDir);
      return Date.now() - info.mtimeMs > 10_000;
    } catch {
      return false;
    }
  }
}

async function withConverterLock<T>(dir: string, fn: () => Promise<T>): Promise<T> {
  const lockDir = `${dir}.setup.lock`;
  await mkdir(path.dirname(lockDir), { recursive: true });
  const started = Date.now();
  while (true) {
    try {
      await mkdir(lockDir);
      await writeFile(path.join(lockDir, "pid"), `${process.pid}\n`, "utf8");
      break;
    } catch (error) {
      const code = error && typeof error === "object" && "code" in error ? error.code : "";
      if (code !== "EEXIST") throw error;
      if (await lockIsStale(lockDir)) {
        await rm(lockDir, { recursive: true, force: true });
        continue;
      }
      if (Date.now() - started > SETUP_LOCK_WAIT_MS) {
        throw new Error(`Timed out waiting for converter setup lock ${lockDir}`);
      }
      await sleep(150);
    }
  }
  try {
    return await fn();
  } finally {
    await rm(lockDir, { recursive: true, force: true });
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
