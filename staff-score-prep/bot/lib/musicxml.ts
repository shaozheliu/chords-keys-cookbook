export type ClefEvent = {
  partId: string;
  measure: string;
  staff: number;
  sign: string;
  line: string;
};

export type StaffRange = {
  partId: string;
  staff: number;
  noteCount: number;
  minMidi: number | null;
  maxMidi: number | null;
  minPitch: string | null;
  maxPitch: string | null;
  ledgerRisk: boolean;
};

export type HarmonyEvent = {
  partId: string;
  measure: string;
  text: string;
};

export type MusicXmlInspect = {
  title: string | null;
  partIds: string[];
  partNames: string[];
  stavesByPart: { partId: string; staves: number | null }[];
  clefs: ClefEvent[];
  octaveShifts: number;
  lyrics: number;
  harmonies: HarmonyEvent[];
  ranges: StaffRange[];
  flags: string[];
};

const STEP_TO_PC: Record<string, number> = {
  C: 0,
  D: 2,
  E: 4,
  F: 5,
  G: 7,
  A: 9,
  B: 11,
};

function midiOf(step: string, octave: number, alter: number): number {
  return (octave + 1) * 12 + (STEP_TO_PC[step] ?? 0) + alter;
}

function pitchName(step: string, octave: number, alter: number): string {
  const acc = alter > 0 ? "#".repeat(alter) : alter < 0 ? "b".repeat(-alter) : "";
  return `${step}${acc}${octave}`;
}

function attr(tag: string, name: string): string | null {
  const match = tag.match(new RegExp(`${name}="([^"]*)"`));
  return match?.[1] ?? null;
}

function inner(block: string, tag: string): string | null {
  const match = block.match(new RegExp(`<${tag}[^>]*>([\\s\\S]*?)</${tag}>`));
  return match?.[1]?.trim() ?? null;
}

export function inspectMusicXml(xml: string): MusicXmlInspect {
  const title =
    inner(xml, "work-title") ??
    xml.match(/<credit-words[^>]*>([^<]*)<\/credit-words>/)?.[1] ??
    null;
  const partIds = [...xml.matchAll(/<score-part id="([^"]+)"/g)].map((m) => m[1]!);
  const partNames = [...xml.matchAll(/<part-name>([^<]*)<\/part-name>/g)].map(
    (m) => m[1]!,
  );
  const partBlocks = [...xml.matchAll(/<part id="([^"]+)">([\s\S]*?)<\/part>/g)];
  const clefs: ClefEvent[] = [];
  const rangesMap = new Map<string, { midi: number[]; names: string[] }>();
  const harmonies: HarmonyEvent[] = [];
  const stavesByPart: { partId: string; staves: number | null }[] = [];
  const flags: string[] = [];

  for (const part of partBlocks) {
    const partId = part[1]!;
    const body = part[2]!;
    const stavesText = body.match(/<staves>(\d+)<\/staves>/)?.[1];
    stavesByPart.push({
      partId,
      staves: stavesText ? Number(stavesText) : 1,
    });
    const measures = [...body.matchAll(/<measure\b([^>]*)>([\s\S]*?)<\/measure>/g)];
    for (const measure of measures) {
      const measureNumber = attr(measure[1] ?? "", "number") ?? "?";
      const measureBody = measure[2]!;
      for (const clef of measureBody.matchAll(/<clef\b([^>]*)>([\s\S]*?)<\/clef>/g)) {
        const staff = Number(attr(clef[1] ?? "", "number") ?? "1");
        const sign = inner(clef[2]!, "sign") ?? "";
        const line = inner(clef[2]!, "line") ?? "";
        clefs.push({ partId, measure: measureNumber, staff, sign, line });
      }
      for (const harmony of measureBody.matchAll(/<harmony\b[\s\S]*?<\/harmony>/g)) {
        const text =
          harmony[0].match(/<kind[^>]*text="([^"]*)"/)?.[1] ??
          inner(harmony[0], "kind") ??
          "";
        harmonies.push({ partId, measure: measureNumber, text });
      }
      for (const note of measureBody.matchAll(/<note\b[\s\S]*?<\/note>/g)) {
        const block = note[0];
        if (block.includes("<rest")) continue;
        const step = inner(block, "step");
        const octaveText = inner(block, "octave");
        if (!step || !octaveText) continue;
        const alter = Number(inner(block, "alter") ?? "0");
        const octave = Number(octaveText);
        const staff = Number(inner(block, "staff") ?? "1");
        const key = `${partId}:${staff}`;
        const entry = rangesMap.get(key) ?? { midi: [], names: [] };
        const midi = midiOf(step, octave, alter);
        entry.midi.push(midi);
        entry.names.push(pitchName(step, octave, alter));
        rangesMap.set(key, entry);
      }
    }
  }

  const ranges: StaffRange[] = [];
  for (const [key, entry] of rangesMap) {
    const [partId, staffText] = key.split(":");
    const staff = Number(staffText);
    const minMidi = Math.min(...entry.midi);
    const maxMidi = Math.max(...entry.midi);
    const minPitch = entry.names[entry.midi.indexOf(minMidi)] ?? null;
    const maxPitch = entry.names[entry.midi.indexOf(maxMidi)] ?? null;
    const staffClefs = clefs.filter((c) => c.partId === partId && c.staff === staff);
    const last = staffClefs[staffClefs.length - 1];
    let ledgerRisk = false;
    if (!last) {
      flags.push(`Part ${partId} staff ${staff} has notes and no clef`);
      ledgerRisk = true;
    } else if (last.sign === "G" && minMidi < 57) {
      ledgerRisk = true;
    } else if (last.sign === "F" && maxMidi > 64) {
      ledgerRisk = true;
    }
    ranges.push({
      partId: partId!,
      staff,
      noteCount: entry.midi.length,
      minMidi,
      maxMidi,
      minPitch,
      maxPitch,
      ledgerRisk,
    });
  }

  if (clefs.length === 0) flags.push("No clef elements found");
  const lyricCount = [...xml.matchAll(/<lyric(?:\s|>)/g)].length;
  const octaveShifts = [...xml.matchAll(/<octave-shift\b/g)].length;

  return {
    title,
    partIds,
    partNames,
    stavesByPart,
    clefs,
    octaveShifts,
    lyrics: lyricCount,
    harmonies,
    ranges,
    flags,
  };
}

export type ChordDegree = {
  value: number;
  alter: number;
  type: "add" | "subtract" | "alter";
};

export type ParsedChord = {
  symbol: string;
  rootStep: string;
  rootAlter: number;
  kind: string;
  degrees: ChordDegree[];
  bassStep: string | null;
  bassAlter: number | null;
};

const KIND_MAP: Record<string, { kind: string; degrees: ChordDegree[] }> = {
  "": { kind: "major", degrees: [] },
  m: { kind: "minor", degrees: [] },
  min: { kind: "minor", degrees: [] },
  maj7: { kind: "major-seventh", degrees: [] },
  m7: { kind: "minor-seventh", degrees: [] },
  "7": { kind: "dominant", degrees: [] },
  sus2: { kind: "suspended-second", degrees: [] },
  sus4: { kind: "suspended-fourth", degrees: [] },
  "7sus4": {
    kind: "suspended-fourth",
    degrees: [{ value: 7, alter: -1, type: "add" }],
  },
  add9: {
    kind: "major",
    degrees: [{ value: 9, alter: 0, type: "add" }],
  },
  "6": { kind: "major-sixth", degrees: [] },
  m6: { kind: "minor-sixth", degrees: [] },
};

export function parseBookChord(symbol: string): ParsedChord {
  const trimmed = symbol.trim();
  const match = trimmed.match(
    /^([A-G])([#b]?)([^/]*?)(?:\/([A-G])([#b]?))?$/,
  );
  if (!match) {
    throw new Error(
      `Chord symbol ${symbol} is not in book style (examples: C, Am, F#m, E/G#, Cmaj7, G7/B)`,
    );
  }
  const quality = match[3] ?? "";
  const mapped = KIND_MAP[quality] ?? { kind: "other", degrees: [] };
  return {
    symbol: trimmed,
    rootStep: match[1]!,
    rootAlter: match[2] === "#" ? 1 : match[2] === "b" ? -1 : 0,
    kind: mapped.kind,
    degrees: mapped.degrees,
    bassStep: match[4] ?? null,
    bassAlter: match[5] === "#" ? 1 : match[5] === "b" ? -1 : match[4] ? 0 : null,
  };
}

function alterXml(alter: number, tag: "root-alter" | "bass-alter"): string {
  if (!alter) return "";
  return `\n        <${tag}>${alter}</${tag}>`;
}

function escapeXml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function degreesXml(degrees: ChordDegree[]): string {
  return degrees
    .map(
      (degree) => `
        <degree>
          <degree-value>${degree.value}</degree-value>
          <degree-alter>${degree.alter}</degree-alter>
          <degree-type>${degree.type}</degree-type>
        </degree>`,
    )
    .join("");
}

export function harmonyXml(chord: ParsedChord, staff: number): string {
  const bass =
    chord.bassStep === null
      ? ""
      : `
      <bass>
        <bass-step>${chord.bassStep}</bass-step>${alterXml(chord.bassAlter ?? 0, "bass-alter")}
      </bass>`;
  return `      <harmony>
        <root>
          <root-step>${chord.rootStep}</root-step>${alterXml(chord.rootAlter, "root-alter")}
        </root>
        <kind text="${escapeXml(chord.symbol)}">${chord.kind}</kind>${bass}${degreesXml(chord.degrees)}
        <staff>${staff}</staff>
      </harmony>
`;
}

function clefStaff(attrs: string): number {
  return Number(attr(`<clef ${attrs}>`, "number") ?? "1");
}

function rewriteClef(clefXml: string, staff: number, sign: string, line: number): string {
  const open = clefXml.match(/^<clef\b[^>]*>/)?.[0] ?? `<clef number="${staff}">`;
  let nextOpen = open;
  if (!/\bnumber="/.test(nextOpen)) {
    nextOpen = nextOpen.replace(/<clef\b/, `<clef number="${staff}"`);
  }
  let body = clefXml.slice(open.length, clefXml.lastIndexOf("</clef>"));
  if (/<sign>[\s\S]*?<\/sign>/.test(body)) {
    body = body.replace(/<sign>[\s\S]*?<\/sign>/, `<sign>${sign}</sign>`);
  } else {
    body = `\n          <sign>${sign}</sign>${body}`;
  }
  if (/<line>[\s\S]*?<\/line>/.test(body)) {
    body = body.replace(/<line>[\s\S]*?<\/line>/, `<line>${line}</line>`);
  } else {
    body = `${body}\n          <line>${line}</line>\n        `;
  }
  return `${nextOpen}${body}</clef>`;
}

export function applyClefChanges(
  xml: string,
  changes: { partId: string; staff: number; sign: string; line: number; measure?: string }[],
): string {
  let next = xml;
  for (const change of changes) {
    const partRe = new RegExp(
      `(<part id="${change.partId}">)([\\s\\S]*?)(</part>)`,
    );
    if (!partRe.test(next)) {
      throw new Error(`Clef change part ${change.partId} was not found`);
    }
    let written = 0;
    next = next.replace(partRe, (_all, open: string, body: string, close: string) => {
      const updated = body.replace(
        /<measure\b([^>]*)>([\s\S]*?)<\/measure>/g,
        (measureAll: string, attrs: string, measureBody: string) => {
          const number = attr(`<measure ${attrs}>`, "number");
          if (change.measure && number !== change.measure) return measureAll;
          const replaced = measureBody.replace(
            /<clef\b([^>]*)>([\s\S]*?)<\/clef>/g,
            (clefAll: string, clefAttrs: string) => {
              if (clefStaff(clefAttrs ?? "") !== change.staff) return clefAll;
              written += 1;
              return rewriteClef(clefAll, change.staff, change.sign, change.line);
            },
          );
          return `<measure${attrs}>${replaced}</measure>`;
        },
      );
      return `${open}${updated}${close}`;
    });
    if (written === 0) {
      throw new Error(
        `Clef change for part ${change.partId} staff ${change.staff}` +
          `${change.measure ? ` measure ${change.measure}` : ""} was not written`,
      );
    }
  }
  return next;
}

export function insertHarmonies(
  xml: string,
  marks: { partId: string; measure: string; symbol: string; staff: number }[],
): string {
  let next = xml.replace(/<harmony\b[\s\S]*?<\/harmony>\s*/g, "");
  for (const mark of marks) {
    const chord = parseBookChord(mark.symbol);
    const block = harmonyXml(chord, mark.staff);
    const partRe = new RegExp(
      `(<part id="${mark.partId}">)([\\s\\S]*?)(</part>)`,
    );
    next = next.replace(partRe, (_all, open: string, body: string, close: string) => {
      const updated = body.replace(
        /<measure\b([^>]*)>([\s\S]*?)<\/measure>/g,
        (measureAll: string, attrs: string, measureBody: string) => {
          const number = attr(`<measure ${attrs}>`, "number");
          if (number !== mark.measure) return measureAll;
          const inserted = measureBody.replace(
            /<note\b/,
            `${block}      <note`,
          );
          return `<measure${attrs}>${inserted}</measure>`;
        },
      );
      return `${open}${updated}${close}`;
    });
  }
  return next;
}
