import { writeFile } from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { readCcmzScore } from "./ccmz.js";

const ccmzPath = process.argv[2];
const outputPath = process.argv[3];
const converterDir = process.argv[4];
const resultPath = process.argv[5];

if (!ccmzPath || !outputPath || !converterDir || !resultPath) {
  console.error(
    "usage: convert-runner.ts <ccmz> <musicxml> <converterDir> <result.json>",
  );
  process.exit(2);
}

const logs: string[] = [];
const onLog = (message: string) => {
  logs.push(message);
};

const xmlMod = await import(
  pathToFileURL(path.join(converterDir, "src/ccxml/app.ts")).href
);

const { score, fileTime, scoreFormat, wrapperType } = await readCcmzScore(ccmzPath);
logs.push(`Parsed CCMZ wrapper type ${wrapperType} score as ${scoreFormat}`);
const xml: string = await xmlMod.default(
  score,
  {
    date: String(fileTime ?? "").split(" ")[0] || "1970-01-01",
    enableShift: true,
    fontScale: 0.65,
  },
  onLog,
);

if (!xml.includes("<score-partwise") || !xml.includes("<pitch")) {
  throw new Error("Converter did not return MusicXML with pitched notes");
}

await writeFile(outputPath, xml, "utf8");
await writeFile(
  resultPath,
  JSON.stringify({
    title: score?.title?.title ?? null,
    bytes: Buffer.byteLength(xml),
    logs,
  }),
  "utf8",
);
