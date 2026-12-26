#!/usr/bin/env python3
"""Build 5 progressions × 3 voicings × 12 keys MusicXML/SVG.

C 大调把位为源。1645 的 4：左 F3，右 A3 C4 F4（低音 La Do Fa）。
其它调由 C 大调整体移调，保持同一把位关系。
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from music21 import bar, chord, clef, harmony, instrument, interval, key, layout, metadata, meter, note, pitch, stream, tempo
from music21.note import Rest

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs/assets/scores/textures/three"
PAGE = ROOT / "docs/data/textures.json"
MSCORE = "/Applications/MuseScore 4.app/Contents/MacOS/mscore"

# 练习页周一到周日用到的 12 个大调。
TONICS = ["C", "G", "D", "A", "E", "B", "F#", "Db", "Ab", "Eb", "Bb", "F"]
TONIC_M21 = {
    "C": "C", "G": "G", "D": "D", "A": "A", "E": "E", "B": "B",
    "F#": "F#", "Db": "D-", "Ab": "A-", "Eb": "E-", "Bb": "B-", "F": "F",
}

# C 大调，带八度。1645 四级右手固定 A3 C4 F4。
VOICINGS = {
    "1645": [
        ("C", ["C3"], ["C4", "E4", "G4"]),
        ("Am7", ["A2"], ["C4", "E4", "G4"]),
        ("F", ["F3"], ["A3", "C4", "F4"]),
        ("G", ["G2"], ["B3", "D4", "G4"]),
    ],
    "2516251": [
        ("Dm7", ["D3"], ["F4", "A4", "C5"]),
        ("G", ["G2"], ["D4", "G4", "B4"]),
        ("C", ["C3"], ["E4", "G4", "C5"]),
        ("Am7", ["A2"], ["E4", "G4", "C5"]),
        ("Dm7", ["D3"], ["C4", "F4", "A4"]),
        ("G", ["G2"], ["B3", "D4", "G4"]),
        ("C", ["C3"], ["C4", "E4", "G4"]),
    ],
    "4536251": [
        ("F", ["F3"], ["C4", "F4", "A4"]),
        ("G", ["G2"], ["B3", "D4", "G4"]),
        ("Em7", ["E3"], ["B3", "D4", "G4"]),
        ("Am7", ["A2"], ["C4", "E4", "G4"]),
        ("Dm7", ["D3"], ["C4", "F4", "A4"]),
        ("G", ["G2"], ["B3", "D4", "G4"]),
        ("C", ["C3"], ["C4", "E4", "G4"]),
    ],
    "1564": [
        ("C", ["C3"], ["C4", "E4", "G4"]),
        ("G", ["G2"], ["B3", "D4", "G4"]),
        ("Am7", ["A2"], ["C4", "E4", "G4"]),
        ("F", ["F3"], ["C4", "F4", "A4"]),
    ],
    "17654325": [
        ("C", ["C3"], ["C4", "E4", "G4"]),
        ("G/B", ["B2"], ["B3", "D4", "G4"]),
        ("Am7", ["A2"], ["C4", "E4", "G4"]),
        ("G", ["G2"], ["B3", "D4", "G4"]),
        ("F", ["F3"], ["C4", "F4", "A4"]),
        ("Em7", ["E3"], ["D4", "G4", "B4"]),
        ("Dm7", ["D3"], ["F4", "A4", "C5"]),
        ("G", ["G2"], ["D4", "G4", "B4"]),
    ],
}

PATTERNS = [
    {
        "id": "block",
        "name": "柱式",
        "feel": "每拍左根、右把位全按。",
        "left": "每拍根音。",
        "right": "每拍把位全部同时按。",
    },
    {
        "id": "half",
        "name": "半分解",
        "feel": "拍 1、3 左根加右把位最低音；拍 2、4 左休、右中加高。",
        "left": "拍 1、3 根音；拍 2、4 休止。",
        "right": "拍 1、3 把位最低音；拍 2、4 中音与高音。",
    },
    {
        "id": "broken",
        "name": "分解",
        "feel": "左根音每拍；右按已定把位做低–中–高–中。",
        "left": "每拍根音。",
        "right": "四分音符：低–中–高–中。",
    },
]


def tonic_slug(tonic: str) -> str:
    return tonic.replace("#", "s")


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
        return rh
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
    for beat, p in enumerate(seq):
        put(lm, lh, float(beat), 1.0)
        put(rm, [p], float(beat), 1.0)


def build_score_c(prog_id: str, pattern_id: str) -> stream.Score:
    score = stream.Score()
    score.metadata = metadata.Metadata()
    score.metadata.title = ""
    score.metadata.composer = ""
    rh_part = stream.PartStaff()
    lh_part = stream.PartStaff()
    piano = instrument.Piano()
    piano.partName = "Piano"
    rh_part.insert(0, piano)
    lh_part.insert(0, instrument.Piano())
    bars = VOICINGS[prog_id]
    for number, (symbol, lh, rh) in enumerate(bars, start=1):
        rm = stream.Measure(number=number)
        lm = stream.Measure(number=number)
        if number == 1:
            for part, staff_clef in ((rm, clef.TrebleClef()), (lm, clef.BassClef())):
                part.insert(0.0, key.Key("C"))
                part.insert(0.0, meter.TimeSignature("4/4"))
                part.insert(0.0, staff_clef)
        write_measure(rm, lm, symbol, lh, rh, pattern_id)
        rh_part.append(rm)
        lh_part.append(lm)
    score.insert(0, rh_part)
    score.insert(0, lh_part)
    score.insert(0, layout.StaffGroup([rh_part, lh_part], name="Piano", symbol="brace", barTogether=True))
    last = len(bars)
    for part in (rh_part, lh_part):
        part.measure(last).rightBarline = bar.Barline("final")
    return score


def transpose_to(score: stream.Score, tonic: str) -> stream.Score:
    if tonic == "C":
        return score
    iv = interval.Interval(pitch.Pitch("C"), pitch.Pitch(TONIC_M21[tonic]))
    score.transpose(iv, inPlace=True)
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
        "focus": "同一条进行换弹法。柱式、半分解、分解各一张。",
        "patterns": PATTERNS,
        "scores": scores,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for stale in OUT_DIR.glob("*"):
        if stale.is_file():
            stale.unlink()
    scores = []
    requested = [arg for arg in sys.argv[1:] if not arg.startswith("-")]
    tonics = requested or TONICS
    for tonic in tonics:
        if tonic not in TONIC_M21:
            raise SystemExit(f"unknown tonic {tonic}")
        slug = tonic_slug(tonic)
        for prog_id in VOICINGS:
            for pattern in PATTERNS:
                item_id = f"{prog_id}-{pattern['id']}-{slug}"
                filename = f"{item_id}.musicxml"
                path = OUT_DIR / filename
                score = build_score_c(prog_id, pattern["id"])
                transpose_to(score, tonic)
                score.write("musicxml", fp=str(path))
                print(path.relative_to(ROOT))
                render_svg(path)
                print(path.with_suffix(".svg").relative_to(ROOT))
                scores.append({
                    "id": item_id,
                    "progressionId": prog_id,
                    "patternId": pattern["id"],
                    "tonic": tonic,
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
