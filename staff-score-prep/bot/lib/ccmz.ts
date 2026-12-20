import { readFile } from "node:fs/promises";
import { listZipNames, readZipFile } from "./zip.js";

export type CcmzScore = {
  title?: { title?: string; composer?: string; subtitle?: string };
  fifths?: number;
  page?: { h?: number; w?: number; x?: number; y?: number };
  defaults?: { lyricfont?: string; wordfont?: string; lines?: unknown };
  footer?: { rights?: string };
  qrcode?: { link?: string; title?: string };
  parts?: {
    measures?: {
      num?: string;
      w?: number;
      staves?: number;
      ticks?: number;
      notes?: unknown[];
      clefs?: { staff?: number; clef?: string }[];
      fifths?: { fifths?: number };
      time?: { beats?: number; beatu?: number };
    }[];
  }[];
  lines?: { lineStaves?: { parti?: number; name?: string }[]; m1?: number }[];
  groups?: unknown[];
};

export type CcmzInspect = {
  path: string;
  bytes: number;
  wrapperType: number;
  zipNames: string[];
  scoreEntry: string;
  scoreFormat: "json" | "xml";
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

export type CcmzScoreRead = {
  wrapperType: number;
  zipNames: string[];
  scoreEntry: string;
  scoreFormat: "json" | "xml";
  fileTime: string | null;
  score: CcmzScore;
};

const LIST_TAGS = new Set([
  "parts",
  "part",
  "measures",
  "measure",
  "notes",
  "note",
  "elems",
  "elem",
  "clefs",
  "clef",
  "lines",
  "line",
  "lineStaves",
  "lineStaff",
  "groups",
  "group",
  "dirs",
  "dir",
  "lyrics",
  "lyric",
  "beams",
  "beam",
  "arts",
  "art",
  "pairs",
  "pair",
  "pdirs",
  "pdir",
]);

const XML_NAME = "__xmlName";

const CONTAINER_CHILD: Record<string, string> = {
  parts: "part",
  measures: "measure",
  notes: "note",
  elems: "elem",
  clefs: "clef",
  lines: "line",
  lineStaves: "lineStaff",
  groups: "group",
  dirs: "dir",
  lyrics: "lyric",
  beams: "beam",
  arts: "art",
  pairs: "pair",
  pdirs: "pdir",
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

function decodeXmlEntities(text: string): string {
  return text
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&amp;/g, "&");
}

type XmlNode = {
  name: string;
  attrs: Record<string, string>;
  children: XmlNode[];
  text: string;
};

function parseXml(xml: string): XmlNode {
  const source = xml.replace(/^\uFEFF/, "").trim();
  let i = 0;

  const skipMisc = () => {
    while (i < source.length) {
      if (source.startsWith("<?", i)) {
        const end = source.indexOf("?>", i);
        if (end < 0) throw new Error("Unclosed XML declaration");
        i = end + 2;
        continue;
      }
      if (source.startsWith("<!--", i)) {
        const end = source.indexOf("-->", i);
        if (end < 0) throw new Error("Unclosed XML comment");
        i = end + 3;
        continue;
      }
      if (source.startsWith("<!", i)) {
        const end = source.indexOf(">", i);
        if (end < 0) throw new Error("Unclosed XML declaration");
        i = end + 1;
        continue;
      }
      if (/\s/.test(source[i]!)) {
        i += 1;
        continue;
      }
      break;
    }
  };

  const parseNode = (): XmlNode => {
    skipMisc();
    if (source[i] !== "<") throw new Error("Expected XML tag");
    i += 1;
    const nameMatch = source.slice(i).match(/^[:A-Za-z0-9_][:A-Za-z0-9._-]*/);
    if (!nameMatch) throw new Error("Invalid XML tag name");
    const name = nameMatch[0]!;
    i += name.length;
    const attrs: Record<string, string> = {};
    while (i < source.length) {
      while (/\s/.test(source[i] ?? "")) i += 1;
      if (source.startsWith("/>", i)) {
        i += 2;
        return { name, attrs, children: [], text: "" };
      }
      if (source[i] === ">") {
        i += 1;
        break;
      }
      const attrMatch = source.slice(i).match(/^([:A-Za-z0-9_][:A-Za-z0-9._-]*)\s*=\s*("([^"]*)"|'([^']*)')/);
      if (!attrMatch) throw new Error(`Invalid XML attribute on <${name}>`);
      attrs[attrMatch[1]!] = decodeXmlEntities(attrMatch[3] ?? attrMatch[4] ?? "");
      i += attrMatch[0]!.length;
    }
    const children: XmlNode[] = [];
    let text = "";
    while (i < source.length) {
      if (source.startsWith("</", i)) {
        const end = source.indexOf(">", i);
        if (end < 0) throw new Error(`Unclosed XML tag </${name}>`);
        const close = source.slice(i + 2, end).trim();
        if (close !== name) throw new Error(`Mismatched XML tag </${close}>`);
        i = end + 1;
        return { name, attrs, children, text: decodeXmlEntities(text) };
      }
      if (source.startsWith("<![CDATA[", i)) {
        const end = source.indexOf("]]>", i);
        if (end < 0) throw new Error("Unclosed CDATA");
        text += source.slice(i + 9, end);
        i = end + 3;
        continue;
      }
      if (source[i] === "<") {
        children.push(parseNode());
        continue;
      }
      text += source[i]!;
      i += 1;
    }
    throw new Error(`Unclosed XML tag <${name}>`);
  };

  skipMisc();
  const root = parseNode();
  return root;
}

function coerceScalar(text: string): string | number | boolean {
  const trimmed = text.trim();
  if (trimmed === "true" || trimmed === "True") return true;
  if (trimmed === "false" || trimmed === "False") return false;
  if (/^-?\d+$/.test(trimmed)) return Number(trimmed);
  if (/^-?\d+\.\d+$/.test(trimmed)) return Number(trimmed);
  return trimmed;
}

function xmlNodeToValue(node: XmlNode): unknown {
  const childGroups = new Map<string, XmlNode[]>();
  for (const child of node.children) {
    const list = childGroups.get(child.name) ?? [];
    list.push(child);
    childGroups.set(child.name, list);
  }
  const attrs = Object.fromEntries(
    Object.entries(node.attrs).map(([key, value]) => [key, coerceScalar(value)]),
  );
  if (node.children.length === 0) {
    const text = node.text.trim();
    if (Object.keys(attrs).length === 0) return text ? coerceScalar(text) : "";
    return text
      ? { [XML_NAME]: node.name, ...attrs, "#text": coerceScalar(text) }
      : { [XML_NAME]: node.name, ...attrs };
  }
  const obj: Record<string, unknown> = { [XML_NAME]: node.name, ...attrs };
  for (const [name, nodes] of childGroups) {
    const values = nodes.map((child) => xmlNodeToValue(child));
    obj[name] = LIST_TAGS.has(name) || values.length > 1 ? values : values[0];
  }
  const text = node.text.trim();
  if (text) obj["#text"] = coerceScalar(text);
  return obj;
}

function asArray<T>(value: T | T[] | undefined | null): T[] {
  if (value == null) return [];
  return Array.isArray(value) ? value : [value];
}

function flattenXmlValue(value: unknown): unknown {
  if (Array.isArray(value)) {
    const items = value.map((item) => flattenXmlValue(item));
    if (items.length === 1 && Array.isArray(items[0])) return items[0];
    return items;
  }
  const rec = asRecord(value);
  if (!rec) return value;
  const xmlName = typeof rec[XML_NAME] === "string" ? rec[XML_NAME] : "";
  const out: Record<string, unknown> = {};
  for (const [key, child] of Object.entries(rec)) {
    if (key === XML_NAME) continue;
    out[key] = flattenXmlValue(child);
  }
  const childTag = CONTAINER_CHILD[xmlName];
  if (childTag) {
    const keys = Object.keys(out);
    if (keys.length === 1 && keys[0] === childTag) {
      const child = out[childTag];
      return Array.isArray(child) ? child : [child];
    }
  }
  if (Array.isArray(out.line) && out.line.length === 1 && typeof out.line[0] !== "object") {
    out.line = out.line[0];
  }
  if (Array.isArray(out.clef) && out.clef.length === 1 && typeof out.clef[0] !== "object") {
    out.clef = out.clef[0];
  }
  return out;
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function pickTitle(raw: Record<string, unknown>): CcmzScore["title"] {
  const titleNode = raw.title;
  if (typeof titleNode === "string") {
    return { title: titleNode, composer: "", subtitle: "" };
  }
  const rec = asRecord(titleNode);
  if (rec) {
    return {
      title: String(rec.title ?? rec["#text"] ?? ""),
      composer: String(rec.composer ?? ""),
      subtitle: String(rec.subtitle ?? ""),
    };
  }
  return {
    title: String(raw.workTitle ?? raw["work-title"] ?? ""),
    composer: String(raw.composer ?? ""),
    subtitle: String(raw.subtitle ?? ""),
  };
}

function normalizeClefName(value: unknown): string {
  const text = String(value ?? "");
  if (/^g|treble$/i.test(text)) return "Treble";
  if (/^f|bass$/i.test(text)) return "Bass";
  return text;
}

function normalizeMeasure(raw: unknown, index: number): NonNullable<CcmzScore["parts"]>[number]["measures"] extends
  | (infer M)[]
  | undefined
  ? M
  : never {
  const rec = asRecord(raw) ?? {};
  const notes = asArray(rec.notes ?? rec.note).map((note) => {
    const n = asRecord(note) ?? {};
    return {
      ...n,
      staff: Number(n.staff ?? 1),
      tick: Number(n.tick ?? 0),
      type: Number(n.type ?? 4),
      elems: asArray(n.elems ?? n.elem).map((elem) => {
        const e = asRecord(elem) ?? {};
        return {
          ...e,
          step: Number(e.step ?? 1),
          octave: Number(e.octave ?? 4),
          line: Number(e.line ?? 0),
          id: String(e.id ?? ""),
        };
      }),
    };
  });
  const clefs = asArray(rec.clefs ?? rec.clef).map((clef) => {
    const c = asRecord(clef) ?? {};
    return {
      ...c,
      staff: Number(c.staff ?? 1),
      tick: Number(c.tick ?? 0),
      clef: normalizeClefName(c.clef ?? c.sign ?? c["#text"]),
    };
  });
  const fifthsRaw = rec.fifths;
  const fifths =
    typeof fifthsRaw === "number"
      ? { fifths: fifthsRaw }
      : asRecord(fifthsRaw)
        ? { fifths: Number((fifthsRaw as { fifths?: unknown }).fifths ?? 0) }
        : undefined;
  const timeRec = asRecord(rec.time);
  return {
    ...rec,
    num: String(rec.num ?? rec.number ?? index + 1),
    w: Number(rec.w ?? rec.width ?? 100),
    staves: Number(rec.staves ?? 1),
    ticks: Number(rec.ticks ?? 480),
    notes,
    clefs,
    fifths,
    time: timeRec
      ? { beats: Number(timeRec.beats ?? 4), beatu: Number(timeRec.beatu ?? timeRec["beat-type"] ?? 4) }
      : undefined,
  } as never;
}

function normalizeScore(raw: unknown): CcmzScore {
  const rec = asRecord(raw) ?? {};
  const nested = asRecord(rec.score) ?? asRecord(rec.ccxml) ?? rec;
  const partsSource = nested.parts ?? nested.part ?? rec.parts ?? rec.part;
  const parts = asArray(partsSource).map((part) => {
    const p = asRecord(part) ?? {};
    const measures = asArray(p.measures ?? p.measure).map((measure, index) =>
      normalizeMeasure(measure, index),
    );
    return { ...p, measures };
  });
  const pageRec = asRecord(nested.page) ?? {};
  const defaultsRec = asRecord(nested.defaults) ?? {};
  const lines = asArray(nested.lines ?? nested.line).map((line) => {
    const l = asRecord(line) ?? {};
    const lineStaves = asArray(l.lineStaves ?? l.lineStaff).map((staff) => {
      const s = asRecord(staff) ?? {};
      return {
        parti: typeof s.parti === "number" ? s.parti : Number(s.parti ?? 0),
        name: s.name != null ? String(s.name) : undefined,
      };
    });
    return {
      ...l,
      m1: typeof l.m1 === "number" ? l.m1 : Number(l.m1 ?? 0),
      lineStaves,
    };
  });
  const fifthsRaw = nested.fifths;
  return {
    ...nested,
    title: pickTitle(nested),
    fifths:
      typeof fifthsRaw === "number"
        ? fifthsRaw
        : Number(asRecord(fifthsRaw)?.fifths ?? nested.fifths ?? 0) || 0,
    page: {
      h: Number(pageRec.h ?? 1700),
      w: Number(pageRec.w ?? 1200),
      x: Number(pageRec.x ?? 0),
      y: Number(pageRec.y ?? 0),
    },
    defaults: {
      lyricfont: String(defaultsRec.lyricfont ?? "SimHei"),
      wordfont: String(defaultsRec.wordfont ?? ""),
      lines: defaultsRec.lines,
    },
    footer: asRecord(nested.footer) ?? { rights: "" },
    qrcode: asRecord(nested.qrcode) ?? { link: "", title: "" },
    parts,
    lines,
    groups: asArray(nested.groups),
  };
}

export function parseScorePayload(text: string): { format: "json" | "xml"; score: CcmzScore } {
  const trimmed = text.replace(/^\uFEFF/, "").trim();
  if (!trimmed) throw new Error("Score entry is empty");
  if (trimmed.startsWith("{") || trimmed.startsWith("[")) {
    return { format: "json", score: normalizeScore(JSON.parse(trimmed)) };
  }
  if (trimmed.startsWith("<")) {
    const root = parseXml(trimmed);
    if (root.name === "score-partwise" || root.name === "score-timewise") {
      throw new Error("Score entry is MusicXML, not a CCMZ score payload");
    }
    return { format: "xml", score: normalizeScore(flattenXmlValue(xmlNodeToValue(root))) };
  }
  throw new Error("Score entry is neither JSON nor XML");
}

function readInfoTime(zip: Buffer, zipNames: string[]): string | null {
  if (!zipNames.includes("info.json")) return null;
  const info = JSON.parse(readZipFile(zip, "info.json").toString("utf8")) as {
    "File Time"?: string;
  };
  return info["File Time"] ?? null;
}

export async function readCcmzScore(filePath: string): Promise<CcmzScoreRead> {
  const buf = await readFile(filePath);
  const { type, zip } = decodeWrapper(buf);
  const zipNames = listZipNames(zip);
  const scoreEntry = type === 1 ? "data.ccxml" : "score.json";
  const payload = readZipFile(zip, scoreEntry).toString("utf8");
  const parsed = parseScorePayload(payload);
  return {
    wrapperType: type,
    zipNames,
    scoreEntry,
    scoreFormat: parsed.format,
    fileTime: readInfoTime(zip, zipNames),
    score: parsed.score,
  };
}

export async function inspectCcmzFile(filePath: string): Promise<CcmzInspect> {
  const buf = await readFile(filePath);
  const parsed = await readCcmzScore(filePath);
  const score = parsed.score;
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
    wrapperType: parsed.wrapperType,
    zipNames: parsed.zipNames,
    scoreEntry: parsed.scoreEntry,
    scoreFormat: parsed.scoreFormat,
    fileTime: parsed.fileTime,
    title: score.title?.title || null,
    composer: score.title?.composer || null,
    subtitle: score.title?.subtitle || null,
    fifths: typeof score.fifths === "number" ? score.fifths : null,
    partCount: parts.length,
    parts,
  };
}
