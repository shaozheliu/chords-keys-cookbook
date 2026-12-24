#!/usr/bin/env python3
"""Build texture MusicXML from docs/materials/textures/catalog.json.

Also writes the page index docs/data/textures.json (no raw pitches).

织体进行谱右手骨架由 catalog 提供：就近连接，禁止四部同向。本脚本不改音高。
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from music21 import bar, chord, clef, harmony, instrument, key, layout, metadata, meter, note, stream, tempo
from music21.note import Rest

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "docs/materials/textures/catalog.json"
OUT_DIR = ROOT / "docs/assets/scores/textures"
PAGE = ROOT / "docs/data/textures.json"


def put_pitches(measure, pitches, offset, ql):
    if len(pitches) == 1:
        n = note.Note(pitches[0])
        n.quarterLength = ql
        measure.insert(offset, n)
        return
    c = chord.Chord(pitches)
    c.quarterLength = ql
    measure.insert(offset, c)


def cycle_notes(pitches, beats, step):
    count = int(beats / step)
    if len(pitches) == 3:
        a, b, c = pitches
        pattern = [a, b, c, b]
    else:
        a, b, c, d = pitches[:4]
        pattern = [a, b, c, d]
    return [pattern[i % len(pattern)] for i in range(count)]


def arp_notes(pitches, beats, step):
    count = int(beats / step)
    high, low, mid = pitches[-1], pitches[0], pitches[1]
    pattern = [high, low, mid, low]
    return [pattern[i % 4] for i in range(count)]


def open_bass(root, beats):
    base = note.Note(root)
    fifth = base.transpose(7)
    octave = base.transpose(12)
    pattern = [base.nameWithOctave, fifth.nameWithOctave, octave.nameWithOctave, fifth.nameWithOctave]
    count = int(beats / 0.5)
    return [pattern[i % 4] for i in range(count)]


def write_event(rm, lm, event, start):
    kind = event["kind"]
    beats = event["beats"]
    lh = event["lh"]
    rh = event["rh"]
    end = start + beats

    if kind in {"whole", "quarter", "eighth"}:
        ql = {"whole": beats, "quarter": 1.0, "eighth": 0.5}[kind]
        hits = int(beats / ql)
        for i in range(hits):
            offset = start + i * ql
            put_pitches(rm, rh, offset, ql)
            put_pitches(lm, lh, offset, ql)
        return end

    if kind in {"broken", "arpeggio"}:
        put_pitches(lm, lh, start, beats)
        seq = cycle_notes(rh, beats, 0.5) if kind == "broken" else arp_notes(rh, beats, 0.5)
        for i, pitch in enumerate(seq):
            put_pitches(rm, [pitch], start + i * 0.5, 0.5)
        return end

    if kind == "half":
        fifth = event.get("lhFifth") or lh[0]
        put_pitches(lm, [lh[0]], start, beats / 2)
        put_pitches(lm, [fifth], start + beats / 2, beats / 2)
        put_pitches(rm, [rh[0]], start, 1.0)
        put_pitches(rm, rh, start + 1.0, 1.0)
        put_pitches(rm, [rh[1]], start + 2.0, 1.0)
        put_pitches(rm, rh, start + 3.0, 1.0)
        return end

    if kind == "half2":
        put_pitches(lm, [lh[0]], start, beats)
        put_pitches(rm, [rh[0]], start, 1.0)
        put_pitches(rm, rh, start + 1.0, 1.0)
        return end

    if kind == "offbeat":
        for i in range(int(beats)):
            put_pitches(lm, [lh[0]], start + i, 1.0)
        put_pitches(rm, rh, start + 1.0, 1.0)
        if beats >= 4:
            put_pitches(rm, rh, start + 3.0, 1.0)
        return end

    if kind == "open":
        seq = open_bass(lh[0], beats)
        for i, pitch in enumerate(seq):
            put_pitches(lm, [pitch], start + i * 0.5, 0.5)
        for i in range(int(beats)):
            put_pitches(rm, rh, start + i, 1.0)
        return end

    if kind == "notes":
        write_timed_hand(rm, event.get("rh") or [], start, beats)
        write_timed_hand(lm, event.get("lh") or [], start, beats)
        return end

    raise ValueError(f"unknown kind {kind}")


def write_timed_hand(measure, events, start, beats):
    cursor = 0.0
    for item in sorted(events, key=lambda entry: entry["offset"]):
        offset = float(item["offset"])
        dur = float(item["dur"])
        if offset > cursor + 0.001:
            rest = Rest()
            rest.quarterLength = offset - cursor
            measure.insert(start + cursor, rest)
        pitches = item.get("pitches") or []
        if pitches:
            put_pitches(measure, pitches, start + offset, dur)
        else:
            rest = Rest()
            rest.quarterLength = dur
            measure.insert(start + offset, rest)
        cursor = offset + dur
    if cursor < beats - 0.001:
        rest = Rest()
        rest.quarterLength = beats - cursor
        measure.insert(start + cursor, rest)


def build_score(item):
    score = stream.Score()
    score.metadata = metadata.Metadata()
    score.metadata.title = item["title"]
    score.metadata.movementName = item["subtitle"]
    score.metadata.composer = "手册样例"
    rh = stream.PartStaff()
    lh = stream.PartStaff()
    piano = instrument.Piano()
    piano.partName = "Piano"
    rh.insert(0, piano)
    lh.insert(0, instrument.Piano())
    for number, events in enumerate(item["measures"], start=1):
        rm = stream.Measure(number=number)
        lm = stream.Measure(number=number)
        if number == 1:
            for part, staff_clef in ((rm, clef.TrebleClef()), (lm, clef.BassClef())):
                part.insert(0.0, key.Key("C"))
                part.insert(0.0, meter.TimeSignature("4/4"))
                part.insert(0.0, staff_clef)
        cursor = 0.0
        for event in events:
            rm.insert(cursor, harmony.ChordSymbol(event["symbol"]))
            cursor = write_event(rm, lm, event, cursor)
        if abs(cursor - 4.0) > 0.01:
            raise ValueError(f"{item['id']} measure {number} lasts {cursor}")
        rh.append(rm)
        lh.append(lm)
    score.insert(0, rh)
    score.insert(0, lh)
    score.insert(0, layout.StaffGroup([rh, lh], name="Piano", symbol="brace", barTogether=True))
    rh.measure(1).insert(0.0, tempo.MetronomeMark(number=72, text="Andante"))
    last = len(item["measures"])
    for part in (rh, lh):
        part.measure(last).rightBarline = bar.Barline("final")
    return score


def page_index(catalog):
    patterns = {p["id"]: p for p in catalog["patterns"]}
    scores = []
    for item in catalog["scores"]:
        pattern = patterns[item["patternId"]]
        scores.append({
            "id": item["id"],
            "scope": item["scope"],
            "layer": item.get("layer") or "basic",
            "progressionId": item["progressionId"],
            "patternId": item["patternId"],
            "role": item["role"],
            "title": item["title"],
            "file": f"assets/scores/textures/{item['file']}",
            "image": f"assets/scores/textures/{Path(item['file']).stem}.svg",
            "note": item["note"],
            "feel": pattern["feel"],
            "left": item.get("left") or pattern["left"],
            "right": item.get("right") or pattern["right"],
            **({"why": item["why"]} if item.get("why") else {}),
        })
    return {
        "focus": catalog["focus"],
        "pass": catalog["pass"],
        "order": catalog["order"],
        "patterns": catalog["patterns"],
        "scores": scores,
    }


def find_musescore():
    candidates = [
        shutil.which("mscore"),
        shutil.which("musescore"),
        "/Applications/MuseScore 4.app/Contents/MacOS/mscore",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def render_preview(musicxml_path: Path, mscore: str) -> Path:
    xml = musicxml_path.read_text(encoding="utf-8")
    xml = re.sub(r"<work-title>.*?</work-title>", "<work-title></work-title>", xml)
    xml = re.sub(r"<movement-title>.*?</movement-title>", "<movement-title></movement-title>", xml)
    xml = re.sub(r'<creator type="composer">.*?</creator>', "", xml)
    svg_path = musicxml_path.with_suffix(".svg")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_xml = Path(tmp) / musicxml_path.name
        tmp_xml.write_text(xml, encoding="utf-8")
        export_base = Path(tmp) / musicxml_path.stem
        subprocess.run(
            [mscore, "-T", "8", "-o", str(export_base.with_suffix(".svg")), str(tmp_xml)],
            check=True,
            capture_output=True,
        )
        exported = Path(tmp) / f"{musicxml_path.stem}-1.svg"
        if not exported.exists():
            exported = export_base.with_suffix(".svg")
        shutil.copyfile(exported, svg_path)
    return svg_path


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mscore = find_musescore()
    requested = [arg for arg in sys.argv[1:] if not arg.startswith("-")]
    missing = [score_id for score_id in requested if not any(item["id"] == score_id for item in catalog["scores"])]
    if missing:
        raise SystemExit("unknown score ids: " + ", ".join(missing))
    for item in catalog["scores"]:
        if requested and item["id"] not in requested:
            continue
        score = build_score(item)
        path = OUT_DIR / item["file"]
        score.write("musicxml", fp=str(path))
        xml = path.read_text(encoding="utf-8")
        xml = xml.replace(
            "<kind>suspended-fourth-seventh</kind>",
            '<kind text="7sus4">suspended-fourth-seventh</kind>',
        )
        path.write_text(xml, encoding="utf-8")
        print(path.relative_to(ROOT))
        if mscore:
            preview = render_preview(path, mscore)
            print(preview.relative_to(ROOT))
    if not mscore:
        print("MuseScore not found; skipped SVG previews")
    PAGE.write_text(json.dumps(page_index(catalog), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(PAGE.relative_to(ROOT))


if __name__ == "__main__":
    main()
