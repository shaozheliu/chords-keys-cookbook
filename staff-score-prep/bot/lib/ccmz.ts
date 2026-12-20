import { readFile } from "node:fs/promises";
import { listZipNames, readZipFile } from "./zip.js";

export type CcmzInspect = {
  path: string;
  bytes: number;
  wrapperType: number;
  zipNames: string[];
  scoreEntry: string;
  fileTime: string | null;
  title: string | null;
  composer: string | null;
  subtitle: string | null;
  fifths: number | null;
  partCount: number;
  parts: {
    index: number;
    name: string | null;
    measures: number;
    staves: number[];
    clefs: { staff: number; clef: string }[];
  }[];
};

function decodeWrapper(buf: Buffer): { type: number; zip: Buffer } {
  if (buf.length < 2) throw new Error("CCMZ file is too small");
  const type = buf[0]!;
  const payload = Buffer.from(buf.subarray(1));
  if (type === 1) return { type, zip: payload };
  if (type === 2) {
    for (let i = 0; i < payload.length; i++) {
      const v = payload[i]!;
      payload[i] = v % 2 === 0 ? v + 1 : v - 1;
    }
    return { type, zip: payload };
  }
  throw new Error(`Unsupported CCMZ wrapper type ${type}`);
}

export async function inspectCcmzFile(filePath: string): Promise<CcmzInspect> {
  const buf = await readFile(filePath);
  const { type, zip } = decodeWrapper(buf);
  const zipNames = listZipNames(zip);
  const scoreEntry = type === 1 ? "data.ccxml" : "score.json";
  const score = JSON.parse(readZipFile(zip, scoreEntry).toString("utf8")) as {
    title?: { title?: string; composer?: string; subtitle?: string };
    fifths?: number;
    parts?: {
      measures?: {
        staves?: number;
        clefs?: { staff?: number; clef?: string }[];
      }[];
    }[];
    lines?: { lineStaves?: { parti?: number; name?: string }[] }[];
  };
  let fileTime: string | null = null;
  if (zipNames.includes("info.json")) {
    const info = JSON.parse(readZipFile(zip, "info.json").toString("utf8")) as {
      "File Time"?: string;
    };
    fileTime = info["File Time"] ?? null;
  }
  const lineNames = new Map<number, string>();
  for (const staff of score.lines?.[0]?.lineStaves ?? []) {
    if (typeof staff.parti === "number" && staff.name) {
      lineNames.set(staff.parti, staff.name);
    }
  }
  const parts = (score.parts ?? []).map((part, index) => {
    const measures = part.measures ?? [];
    const staves = [...new Set(measures.map((m) => m.staves ?? 1))];
    const clefs: { staff: number; clef: string }[] = [];
    const seen = new Set<string>();
    for (const measure of measures) {
      for (const clef of measure.clefs ?? []) {
        const staff = clef.staff ?? 1;
        const name = clef.clef ?? "";
        const key = `${staff}:${name}`;
        if (!seen.has(key)) {
          seen.add(key);
          clefs.push({ staff, clef: name });
        }
      }
    }
    return {
      index,
      name: lineNames.get(index) ?? null,
      measures: measures.length,
      staves,
      clefs,
    };
  });
  return {
    path: filePath,
    bytes: buf.length,
    wrapperType: type,
    zipNames,
    scoreEntry,
    fileTime,
    title: score.title?.title ?? null,
    composer: score.title?.composer ?? null,
    subtitle: score.title?.subtitle ?? null,
    fifths: typeof score.fifths === "number" ? score.fifths : null,
    partCount: parts.length,
    parts,
  };
}
