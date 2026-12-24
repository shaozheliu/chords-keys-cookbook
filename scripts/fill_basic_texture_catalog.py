#!/usr/bin/env python3
"""Fill missing basic-layer progression × T1–T8 entries in the texture catalog.

右手和弦骨架：就近连接（共同音留住，其余声部走最近音），禁止四部同向
（低音+右手三声部不得同时全上或全下）。两声部同向可以；不禁止平行五度/八度。
左手织体（根音、五音、开放低音、17654325 级进）保持原样。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "docs/materials/textures/catalog.json"
PROGRESSIONS = ROOT / "docs/data/progressions.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))

PATTERNS = ("T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8")

KIND = {
    "T1": "whole",
    "T2": "quarter",
    "T3": "eighth",
    "T4": "broken",
    "T5": "arpeggio",
    "T6": "half",
    "T7": "offbeat",
    "T8": "open",
}

FILE_SLUG = {
    "T1": "whole-block",
    "T2": "quarter-block",
    "T3": "eighth-block",
    "T4": "broken",
    "T5": "pop-arpeggio",
    "T6": "half-broken",
    "T7": "offbeat",
    "T8": "open-bass",
}

ROLE = {
    "T1": "听清",
    "T2": "稳",
    "T3": "推进",
    "T4": "流动",
    "T5": "抒情",
    "T6": "常用",
    "T7": "轻快",
    "T8": "加厚",
}

NOTE = {
    "T1": "先听清每个和弦，再加快。",
    "T2": "进行练习的默认弹法。",
    "T3": "推进，但音还是叠在一起。",
    "T4": "主歌叙述。踩延音踏板。",
    "T5": "抒情主歌。",
    "T6": "低音托住，右手有柱式。",
    "T7": "轻快。右手只在反拍点和弦。",
    "T8": "副歌加厚。",
}

SUBTITLE_TAIL = {
    "T1": "每个和弦只按一次",
    "T2": "左右手每拍一起按",
    "T3": "左右手八分音符柱式",
    "T4": "左手保持，右手八分分解",
    "T5": "左手保持，右手高-低-中-低",
    "T6": "左手根音五音，右手单音加柱式",
    "T7": "左手每拍根音，右手第2和第4拍",
    "T8": "左手1-5-8-5，右手四分柱式",
}

# Handbook C-major voicings, aligned with existing 1645 catalog scores.
VOICINGS = {
    "Cmaj7": {
        "lh": ["C3"],
        "rh": ["G4", "B4", "E5"],
        "bass": "C3",
        "lhFifth": "G3",
        "open": "C2",
    },
    "Am7": {
        "lh": ["A2", "E3", "A3"],
        "rh": ["C4", "E4", "G4", "C5"],
        "bass": "A2",
        "lhFifth": "E3",
        "open": "A2",
    },
    "F": {
        "lh": ["F2", "C3"],
        "rh": ["A3", "C4", "F4"],
        "rh_t8": ["A4", "C5", "F5"],
        "bass": "F2",
        "lhFifth": "C3",
        "open": "F2",
    },
    "G7": {
        "lh": ["G2", "D3", "F3"],
        "rh": ["G4", "B4", "D5", "G5"],
        "bass": "G2",
        "lhFifth": "D3",
        "open": "G2",
    },
    "Cadd9": {
        "lh": ["C3", "G3"],
        "rh": ["D4", "E4", "G4"],
        "bass": "C3",
        "lhFifth": "G3",
        "open": "C2",
    },
    "Fmaj7": {
        "lh": ["F2", "F3"],
        "rh": ["A4", "C5", "E5"],
        "bass": "F2",
        "lhFifth": "C3",
        "open": "F2",
    },
    "Em7": {
        "lh": ["E2", "B2"],
        "rh": ["G4", "B4", "D5"],
        "bass": "E2",
        "lhFifth": "B2",
        "open": "E2",
    },
    "Dm7": {
        "lh": ["D3", "A3"],
        "rh": ["C4", "F4", "A4"],
        "bass": "D3",
        "lhFifth": "A3",
        "open": "D2",
    },
    "G7/B": {
        "lh": ["B2", "D3", "F3"],
        "rh": ["G4", "B4", "D5", "G5"],
        "bass": "B2",
        "lhFifth": "D3",
        "open": "B1",
    },
    "A7": {
        "lh": ["A2", "E3", "G3"],
        "rh": ["A3", "C#4", "E4", "A4"],
        "bass": "A2",
        "lhFifth": "E3",
        "open": "A2",
    },
    "G7sus4": {
        "lh": ["G2", "D3", "F3"],
        "rh": ["G4", "C5", "D5", "G5"],
        "bass": "G2",
        "lhFifth": "D3",
        "open": "G2",
    },
}

# Harmonic rhythm in C major. 2516251 is a 4-bar turnaround, not one chord per bar.
RHYTHM = {
    "1645": [[("Cmaj7", 4)], [("Am7", 4)], [("F", 4)], [("G7", 4)]],
    "1564": [[("Cadd9", 4)], [("G7", 4)], [("Am7", 4)], [("F", 4)]],
    "4536251": [
        [("Fmaj7", 4)],
        [("G7", 4)],
        [("Em7", 4)],
        [("Am7", 4)],
        [("Dm7", 4)],
        [("G7", 4)],
        [("Cmaj7", 4)],
    ],
    "17654325": [
        [("Cmaj7", 4)],
        [("G7/B", 4)],
        [("Am7", 4)],
        [("G7", 4)],
        [("Fmaj7", 4)],
        [("Em7", 4)],
        [("Dm7", 4)],
        [("G7", 4)],
    ],
    "2516251": [
        [("Dm7", 2), ("G7", 2)],
        [("Cmaj7", 2), ("A7", 2)],
        [("Dm7", 2), ("G7sus4", 2)],
        [("Cmaj7", 4)],
    ],
}

ORNAMENT_MARKER = '    {\n      "id": "1645-T2-ornament",'


def dump_event(event: dict) -> str:
    return json.dumps(event, ensure_ascii=False)


def connected_rh(prog_id: str) -> list[list[str]]:
    from texture_voice_lead import rh_names_for
    return rh_names_for(prog_id)


def make_event(symbol: str, beats: int, pattern_id: str, rh: list[str] | None = None) -> dict:
    voicing = VOICINGS[symbol]
    kind = KIND[pattern_id]
    if kind == "half" and beats < 4:
        kind = "half2"
    if rh is None:
        rh = voicing["rh"]
    if kind == "open":
        return {"symbol": symbol, "beats": beats, "kind": kind, "lh": [voicing["open"]], "rh": rh}
    if kind == "offbeat":
        return {"symbol": symbol, "beats": beats, "kind": kind, "lh": [voicing["bass"]], "rh": rh}
    if kind == "half":
        return {
            "symbol": symbol,
            "beats": beats,
            "kind": kind,
            "lh": [voicing["bass"]],
            "lhFifth": voicing["lhFifth"],
            "rh": rh,
        }
    if kind == "half2":
        return {"symbol": symbol, "beats": beats, "kind": kind, "lh": [voicing["bass"]], "rh": rh}
    return {"symbol": symbol, "beats": beats, "kind": kind, "lh": voicing["lh"], "rh": rh}


def format_score(item: dict) -> str:
    lines = [
        "    {",
        f'      "id": {json.dumps(item["id"], ensure_ascii=False)},',
        f'      "layer": {json.dumps(item["layer"])},',
        f'      "scope": {json.dumps(item["scope"])},',
        f'      "progressionId": {json.dumps(item["progressionId"])},',
        f'      "patternId": {json.dumps(item["patternId"])},',
        f'      "role": {json.dumps(item["role"], ensure_ascii=False)},',
        f'      "title": {json.dumps(item["title"], ensure_ascii=False)},',
        f'      "subtitle": {json.dumps(item["subtitle"], ensure_ascii=False)},',
        f'      "file": {json.dumps(item["file"])},',
        f'      "note": {json.dumps(item["note"], ensure_ascii=False)},',
        '      "measures": [',
    ]
    for i, measure in enumerate(item["measures"]):
        comma = "," if i < len(item["measures"]) - 1 else ""
        if len(measure) == 1:
            lines.append(f"        [{dump_event(measure[0])}]{comma}")
        else:
            lines.append("        [")
            for j, event in enumerate(measure):
                ev_comma = "," if j < len(measure) - 1 else ""
                lines.append(f"          {dump_event(event)}{ev_comma}")
            lines.append(f"        ]{comma}")
    lines.append("      ]")
    lines.append("    }")
    return "\n".join(lines)


def covered_pairs(catalog: dict) -> set[tuple[str, str]]:
    pairs = set()
    for item in catalog["scores"]:
        if (item.get("layer") or "basic") != "basic":
            continue
        pairs.add((item["progressionId"], item["patternId"]))
    return pairs


def build_score(prog: dict, pattern: dict, pattern_id: str) -> dict:
    rhs = connected_rh(prog["id"])
    index = 0
    measures = []
    for bar in RHYTHM[prog["id"]]:
        events = []
        for symbol, beats in bar:
            events.append(make_event(symbol, beats, pattern_id, rhs[index]))
            index += 1
        measures.append(events)
    return {
        "id": f"{prog['id']}-{pattern_id}",
        "layer": "basic",
        "scope": "progression",
        "progressionId": prog["id"],
        "patternId": pattern_id,
        "role": ROLE[pattern_id],
        "title": f"{prog['id']} {pattern['name']}",
        "subtitle": f"C大调 {prog['id']} / {SUBTITLE_TAIL[pattern_id]}",
        "file": f"{prog['id']}-{pattern_id}-{FILE_SLUG[pattern_id]}.musicxml",
        "note": NOTE[pattern_id],
        "measures": measures,
    }


def rewrite_basic_rh(catalog: dict) -> list[str]:
    from texture_voice_lead import flatten_rhythm

    cache = {prog_id: connected_rh(prog_id) for prog_id in RHYTHM}
    expected = {prog_id: [sym for _, sym, _ in flatten_rhythm(prog_id)] for prog_id in RHYTHM}
    changed = []
    for item in catalog["scores"]:
        if (item.get("layer") or "basic") != "basic":
            continue
        prog_id = item.get("progressionId")
        if prog_id not in cache:
            continue
        rhs = cache[prog_id]
        symbols = expected[prog_id]
        index = 0
        mutated = False
        for measure in item["measures"]:
            for event in measure:
                if index >= len(symbols):
                    raise SystemExit(f"{item['id']} has extra events")
                if event["symbol"] != symbols[index]:
                    raise SystemExit(f"{item['id']}: {event['symbol']} != {symbols[index]}")
                if event.get("rh") != rhs[index]:
                    event["rh"] = list(rhs[index])
                    mutated = True
                index += 1
        if index != len(symbols):
            raise SystemExit(f"{item['id']} expected {len(symbols)} events, got {index}")
        if mutated:
            changed.append(item["id"])
    return changed


def main() -> None:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    if "--rewrite" in sys.argv:
        changed = rewrite_basic_rh(catalog)
        CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for score_id in changed:
            print(score_id)
        print(f"rewrote rh on {len(changed)} basic scores")
        return
    progressions = json.loads(PROGRESSIONS.read_text(encoding="utf-8"))["progressions"]
    patterns = {item["id"]: item for item in catalog["patterns"]}
    have = covered_pairs(catalog)
    new_scores = []
    for prog in progressions:
        if prog["id"] not in RHYTHM:
            raise SystemExit(f"no harmonic rhythm for {prog['id']}")
        for pattern_id in PATTERNS:
            if (prog["id"], pattern_id) in have:
                continue
            new_scores.append(build_score(prog, patterns[pattern_id], pattern_id))
    if not new_scores:
        print("catalog already has every basic progression × T1–T8")
        return
    text = CATALOG.read_text(encoding="utf-8")
    if ORNAMENT_MARKER not in text:
        raise SystemExit("cannot find ornament insertion point in catalog.json")
    block = ",\n".join(format_score(item) for item in new_scores) + ",\n"
    CATALOG.write_text(text.replace(ORNAMENT_MARKER, block + ORNAMENT_MARKER, 1), encoding="utf-8")
    json.loads(CATALOG.read_text(encoding="utf-8"))
    for item in new_scores:
        print(item["id"])
    print(f"added {len(new_scores)} basic scores")


if __name__ == "__main__":
    main()
