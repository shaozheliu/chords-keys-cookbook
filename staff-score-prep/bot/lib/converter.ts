import { spawn } from "node:child_process";
import { mkdir, access, writeFile, readFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { agentRoot } from "./paths.js";

const CONVERTER_REPO = "https://github.com/bszapp/ccmz-to-midi.git";
const CONVERTER_BRANCH = "2";

export function converterCacheDir(): string {
  return (
    process.env.CCMZ_CONVERTER_DIR ??
    path.join(os.homedir(), ".cache", "staff-score-prep", "ccmz-to-midi")
  );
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

export async function ensureConverter(): Promise<string> {
  const dir = converterCacheDir();
  const marker = path.join(dir, "src", "ccxml", "app.ts");
  if (!(await exists(marker))) {
    await mkdir(path.dirname(dir), { recursive: true });
    const cloned = await run(
      "git",
      ["clone", "--depth", "1", "--branch", CONVERTER_BRANCH, CONVERTER_REPO, dir],
      path.dirname(dir),
    );
    if (cloned.code !== 0) {
      throw new Error(
        `Failed to clone ccmz-to-midi: ${cloned.stderr || cloned.stdout}`,
      );
    }
  }
  const jszip = path.join(dir, "node_modules", "jszip");
  const xmlbuilder = path.join(dir, "node_modules", "xmlbuilder2");
  if (!(await exists(jszip)) || !(await exists(xmlbuilder))) {
    const installed = await run(
      "npm",
      ["install", "--omit=dev", "--no-fund", "--no-audit"],
      dir,
    );
    if (installed.code !== 0) {
      throw new Error(
        `Failed to install converter dependencies: ${installed.stderr || installed.stdout}`,
      );
    }
  }
  return dir;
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
