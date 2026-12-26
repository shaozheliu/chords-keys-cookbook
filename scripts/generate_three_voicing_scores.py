#!/usr/bin/env python3
"""Build 5 progressions × 3 voicings MusicXML/SVG from the confirmed C-major tables.

Source of pitches: Project store docs/five-progressions-three-voicings.md
Does not read existing texture MusicXML.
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
from music21.pitch import Pitch

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs/assets/scores/textures/three"
PAGE = ROOT / "docs/data/textures.json"
MSCORE = "/Applications/MuseScore 4.app/Contents/MacOS/mscore"

PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# C 大调文字谱（拍内音名，无八度）。1645 的 4 右 FACF 四个音。
VOICINGS = {
    "1645": [
        ("C", "C", ["C", "E", "G"]),
        ("Am7", "A", ["C", "E", "G"]),
        ("F", "F", ["F", "A", "C", "F"]),
        ("G", "G", ["B", "D", "G"]),
    ],
    "2516251": [
        ("Dm7", "D", ["F", "A", "C"]),
        ("G", "G", ["D", "G", "B"]),
        ("C", "C", ["E", "G", "C"]),
        ("Am7", "A", ["E", "G", "C"]),
        ("Dm7", "D", ["C", "F", "A"]),
        ("G", "G", ["B", "D", "G"]),
        ("C", "C", ["C", "E", "G"]),
    ],
    "4536251": [
        ("F", "F", ["C", "F", "A"]),
        ("G", "G", ["B", "D", "G"]),
        ("Em7", "E", ["B", "D", "G"]),
        ("Am7", "A", ["C", "E", "G"]),
        ("Dm7", "D", ["C", "F", "A"]),
        ("G", "G", ["B", "D", "G"]),
        ("C", "C", ["C", "E", "G"]),
    ],
    "1564": [
        ("C", "C", ["C", "E", "G"]),
        ("G", "G", ["B", "D", "G"]),
        ("Am7", "A", ["C", "E", "G"]),
        ("F", "F", ["C", "F", "A"]),
    ],
    "17654325": [
        ("C", "C", ["C", "E", "G"]),
        ("G/B", "B", ["B", "D", "G"]),
        ("Am7", "A", ["C", "E", "G"]),
        ("G", "G", ["B", "D", "G"]),
        ("F", "F", ["C", "F", "A"]),
        ("Em7", "E", ["D", "G", "B"]),
        ("Dm7", "D", ["F", "A", "C"]),
        ("G", "G", ["D", "G", "B"]),
    ],
}

PATTERNS = [
    {
        "id": "block",
        "name": "柱式和弦",
        "feel": "每拍左根、右把位全按。",
        "left": "每拍根音。",
        "right": "每拍把位全部同时按。",
    },
    {
        "id": "half",
        "name": "半分解和弦",
        "feel": "拍 1、3 左根加右把位最低音；拍 2、4 左休、右中加高。",
        "left": "拍 1、3 根音；拍 2、4 休止。",
        "right": "拍 1、3 把位最低音；拍 2、4 中音与高音。",
    },
    {
        "id": "broken",
        "name": "分解和弦",
        "feel": "左根音每拍；右按已定把位做低–中–高–中（1645 的 4 为 F A C F）。",
        "left": "每拍根音。",
        "right": "四分音符：低–中–高–中。",
    },
]


def midi_of(name: str, octave: int) -> int:
    return 12 * (octave + 1) + PC[name]


LH_OCTAVE = {"C": 3, "D": 3, "E": 3, "F": 3, "G": 2, "A": 2, "B": 2}


def lh_pitch(name: str) -> str:
    return Pitch(midi=midi_of(name, LH_OCTAVE[name])).nameWithOctave.replace("-", "b")


def rh_pitches(names: list[str]) -> list[str]:
    out = []
    last = 47  # below B2
    for i, name in enumerate(names):
        octave = 3 if (i == 0 and name == "B") else 4
        midi = midi_of(name, octave)
        while midi <= last:
            midi += 12
        out.append(Pitch(midi=midi).nameWithOctave.replace("-", "b"))
        last = midi
    return out


def put(measure, pitches: list[str], offset: float, ql: float) -> None:
    if not pitches:
        r = Rest()
        r.quarterLength = ql
        measure.insert(offset, r)
        return
    if len(pitches) == 1:
        n = note.Note(pitches[0])
        n.quarterLength = ql
        measure.insert(offset, n)
        return
    c = chord.Chord(pitches)
    c.quarterLength = ql
    measure.insert(offset, c)


def broken_rh_seq(rh: list[str]) -> list[str]:
    if len(rh) == 4:
        return rh  # 1645 的 4：F A C F
    a, b, c = rh
    return [a, b, c, b]


def write_measure(rm, lm, symbol: str, lh: list[str], rh: list[str], pattern_id: str) -> None:
    rm.insert(0.0, harmony.ChordSymbol(symbol))
    if pattern_id == "block":
        for beat in range(4):
            put(lm, lh, float(beat), 1.0)
            put(rm, rh, float(beat), 1.0)
        return
    if pattern_id == "half":
        low, mid_high = [rh[0]], rh[1:3]
        for beat in (0, 2):
            put(lm, lh, float(beat), 1.0)
            put(rm, low, float(beat), 1.0)
        for beat in (1, 3):
            put(lm, [], float(beat), 1.0)
            put(rm, mid_high, float(beat), 1.0)
        return
    seq = broken_rh_seq(rh)
    for beat, pitch in enumerate(seq):
        put(lm, lh, float(beat), 1.0)
        put(rm, [pitch], float(beat), 1.0)


def build_score(prog_id: str, pattern_id: str, title: str) -> stream.Score:
    score = stream.Score()
    score.metadata = metadata.Metadata()
    score.metadata.title = title
    score.metadata.composer = "手册样例"
    rh_part = stream.PartStaff()
    lh_part = stream.PartStaff()
    piano = instrument.Piano()
    piano.partName = "Piano"
    rh_part.insert(0, piano)
    lh_part.insert(0, instrument.Piano())
    bars = VOICINGS[prog_id]
    for number, (symbol, bass, right_names) in enumerate(bars, start=1):
        rm = stream.Measure(number=number)
        lm = stream.Measure(number=number)
        if number == 1:
            for part, staff_clef in ((rm, clef.TrebleClef()), (lm, clef.BassClef())):
                part.insert(0.0, key.Key("C"))
                part.insert(0.0, meter.TimeSignature("4/4"))
                part.insert(0.0, staff_clef)
        write_measure(rm, lm, symbol, [lh_pitch(bass)], rh_pitches(right_names), pattern_id)
        rh_part.append(rm)
        lh_part.append(lm)
    score.insert(0, rh_part)
    score.insert(0, lh_part)
    score.insert(0, layout.StaffGroup([rh_part, lh_part], name="Piano", symbol="brace", barTogether=True))
    rh_part.measure(1).insert(0.0, tempo.MetronomeMark(number=72, text="Andante"))
    last = len(bars)
    for part in (rh_part, lh_part):
        part.measure(last).rightBarline = bar.Barline("final")
    return score


def render_svg(musicxml_path: Path) -> Path:
    svg_path = musicxml_path.with_suffix(".svg")
    xml = musicxml_path.read_text(encoding="utf-8")
    xml = re.sub(r"<work-title>.*?</work-title>", "<work-title></work-title>", xml)
    xml = re.sub(r"<movement-title>.*?</movement-title>", "<movement-title></movement-title>", xml)
    xml = re.sub(r'<creator type="composer">.*?</creator>', "", xml)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_xml = Path(tmp) / musicxml_path.name
        tmp_xml.write_text(xml, encoding="utf-8")
        export_base = Path(tmp) / musicxml_path.stem
        subprocess.run(
            [MSCORE, "-T", "8", "-o", str(export_base.with_suffix(".svg")), str(tmp_xml)],
            check=True,
            capture_output=True,
        )
        exported = Path(tmp) / f"{musicxml_path.stem}-1.svg"
        if not exported.exists():
            exported = export_base.with_suffix(".svg")
        shutil.copyfile(exported, svg_path)
    return svg_path


def page_index(scores: list[dict]) -> dict:
    return {
        "focus": "同一条进行换弹法。柱式和弦、半分解和弦、分解和弦各一张。",
        "patterns": PATTERNS,
        "scores": scores,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scores = []
    for prog_id, bars in VOICINGS.items():
        for pattern in PATTERNS:
            title = f"{prog_id} · {pattern['name']}"
            item_id = f"{prog_id}-{pattern['id']}"
            filename = f"{item_id}.musicxml"
            path = OUT_DIR / filename
            score = build_score(prog_id, pattern["id"], title)
            score.write("musicxml", fp=str(path))
            print(path.relative_to(ROOT))
            svg = render_svg(path)
            print(svg.relative_to(ROOT))
            scores.append({
                "id": item_id,
                "progressionId": prog_id,
                "patternId": pattern["id"],
                "title": title,
                "file": f"assets/scores/textures/three/{filename}",
                "image": f"assets/scores/textures/three/{item_id}.svg",
                "left": pattern["left"],
                "right": pattern["right"],
                "note": pattern["feel"],
            })
    PAGE.write_text(json.dumps(page_index(scores), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(PAGE.relative_to(ROOT), file=sys.stderr)


if __name__ == "__main__":
    main()
