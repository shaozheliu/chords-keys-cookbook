#!/usr/bin/env python3
"""Fill missing ornament-layer progression × T1–T8 entries.

Keeps the first 1645 batch (T2/T4/T5/T6/T7). New scores use the same recipes:
common-tone voice leading, weak-beat passing/neighbor, diatonic add9.
Walking bass only where that texture's basic layer already walks (17654325 T2/T4/T8).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fill_basic_texture_catalog import RHYTHM, VOICINGS

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "docs/materials/textures/catalog.json"

PATTERNS = ("T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8")
DIATONIC = {0, 2, 4, 5, 7, 9, 11}
PC = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4,
    "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9,
    "A#": 10, "Bb": 10, "B": 11,
}
PC_NAME = {0: "C", 1: "C#", 2: "D", 3: "Eb", 4: "E", 5: "F", 6: "F#", 7: "G", 8: "Ab", 9: "A", 10: "Bb", 11: "B"}
CHORD_PCS = {
    "Cmaj7": {0, 4, 7, 11},
    "Am7": {9, 0, 4, 7},
    "F": {5, 9, 0},
    "G7": {7, 11, 2, 5},
    "Cadd9": {0, 2, 4, 7},
    "Fmaj7": {5, 9, 0, 4},
    "Em7": {4, 7, 11, 2},
    "Dm7": {2, 5, 9, 0},
    "G7/B": {7, 11, 2, 5},
    "A7": {9, 1, 4, 7},
    "G7sus4": {7, 0, 2, 5},
}
NINTH_PC = {
    "Cmaj7": 2, "Am7": 11, "F": 7, "G7": 9, "Cadd9": 2, "Fmaj7": 7,
    "Em7": 5, "Dm7": 4, "G7/B": 9, "A7": 11, "G7sus4": 9,
}
WALK_T2 = ["C3", "B2", "A2", "G2", "F2", "E2", "D2", "G2"]
WALK_T8 = ["C2", "B1", "A1", "G1", "F1", "E2", "D2", "G2"]

TITLES = {
    "T1": "全小节柱式 · 声部连接",
    "T2": "四分柱式 · 声部连接",
    "T3": "二八柱式 · 声部连接",
    "T4": "上行分解 · 小节末经过音",
    "T5": "流行琶音 · 加九",
    "T6": "半分解 · 邻音",
    "T7": "反拍和弦 · 声部连接",
    "T8": "开放低音 · 声部连接",
}
SUBTITLES = {
    "T1": "共同音不动，其余音级进",
    "T2": "共同音不动，其余音级进",
    "T3": "八分柱式节奏不变，右手按共同音连接",
    "T4": "最后一个弱拍八分用经过音接到下一和弦",
    "T5": "琶音骨架不变，其中一个音换成自然九度",
    "T6": "弱拍邻音离开，再回到同一个和弦音",
    "T7": "反拍位置不变，右手按共同音连接",
    "T8": "左手 1-5-8-5 不变，右手按共同音连接",
}


def to_midi(name: str) -> int:
    match = re.match(r"^([A-G][#b]?)(-?\d+)$", name)
    if not match:
        raise ValueError(name)
    return PC[match.group(1)] + (int(match.group(2)) + 1) * 12


def from_midi(midi: int) -> str:
    return f"{PC_NAME[midi % 12]}{midi // 12 - 1}"


def spell(midis: list[int]) -> str:
    return "–".join(re.sub(r"-?\d", "", from_midi(m)) for m in midis)


def names(midis: list[int]) -> list[str]:
    return [from_midi(m) for m in midis]


def nearest(midi: int, pcs: set[int]) -> int:
    best = None
    for delta in range(0, 13):
        for sign in ((0,) if delta == 0 else (-1, 1)):
            cand = midi + sign * delta
            if 24 <= cand <= 96 and cand % 12 in pcs:
                return cand
        if best is not None:
            return best
    return midi


def seed_voicing(symbol: str) -> list[int]:
    out = []
    seen = set()
    for pitch in VOICINGS[symbol]["rh"]:
        midi = to_midi(pitch)
        pc = midi % 12
        if pc in seen:
            continue
        seen.add(pc)
        out.append(midi)
        if len(out) == 3:
            break
    return out


def voice_lead(prev: list[int], symbol: str) -> list[int]:
    pcs = set(CHORD_PCS[symbol])
    remaining = set(pcs)
    result = [None] * len(prev)
    for i, midi in enumerate(prev):
        if midi % 12 in remaining:
            result[i] = midi
            remaining.discard(midi % 12)
    for i, midi in enumerate(prev):
        if result[i] is None:
            nxt = nearest(midi, remaining or pcs)
            result[i] = nxt
            remaining.discard(nxt % 12)
    filled = [item for item in result if item is not None]
    while len(filled) < 3:
        leftover = pcs - {item % 12 for item in filled}
        filled.append(nearest(filled[-1] if filled else 64, leftover or pcs))
    return filled[:3]


def diatonic_between(start: int, target: int) -> int | None:
    if start == target:
        return None
    step = 1 if target > start else -1
    found = []
    midi = start + step
    while midi != target:
        pc = midi % 12
        if pc in DIATONIC or pc == target % 12:
            if 0 < abs(midi - start) < abs(target - start):
                found.append(midi)
        midi += step
        if abs(midi - start) > 24:
            break
    if not found:
        return None
    mid = (start + target) / 2
    found.sort(key=lambda item: (abs(item - mid), abs(item - start)))
    pick = found[0]
    if abs(pick - start) < 2 and abs(target - start) <= 2:
        return None
    return pick


def neighbor(midi: int, avoid: int | None = None) -> int:
    for delta in (-2, -1, 1, 2, -3, 3):
        cand = midi + delta
        if cand % 12 in DIATONIC and cand != avoid:
            return cand
    return midi - 2


def hit(offset: float, dur: float, pitches: list[str]) -> dict:
    return {"offset": offset, "dur": dur, "pitches": pitches}


def cycle3(voicing: list[int], count: int) -> list[int]:
    a, b, c = voicing
    pat = [a, b, c, b]
    return [pat[i % 4] for i in range(count)]


def open_lh(root: str, beats: float) -> list[dict]:
    base = to_midi(root)
    pat = [base, base + 7, base + 12, base + 7]
    count = int(beats / 0.5)
    return [hit(i * 0.5, 0.5, [from_midi(pat[i % 4])]) for i in range(count)]


def pulses(beats: float, step: float, pitches: list[str]) -> list[dict]:
    count = int(round(beats / step))
    return [hit(i * step, step, pitches) for i in range(count)]


def walking_root(prog_id: str, pattern_id: str, bar_index: int, symbol: str) -> str | None:
    if prog_id != "17654325":
        return None
    if pattern_id in {"T2", "T4"}:
        return WALK_T2[bar_index]
    if pattern_id == "T8":
        return WALK_T8[bar_index]
    return None


def flatten_rhythm(prog_id: str) -> list[tuple[int, str, float]]:
    out = []
    for bar_i, bar in enumerate(RHYTHM[prog_id]):
        for symbol, beats in bar:
            out.append((bar_i, symbol, float(beats)))
    return out


def compact(midis: list[int]) -> list[int]:
    out = list(midis)
    for _ in range(8):
        if max(out) - min(out) <= 12:
            break
        i = out.index(max(out))
        lowered = out[i] - 12
        if lowered < 52:
            break
        out[i] = lowered
    return out


BATCH_1645 = None


def connected_voicings(prog_id: str) -> list[list[int]]:
    global BATCH_1645
    if BATCH_1645 is None:
        BATCH_1645 = [
            [to_midi("G4"), to_midi("B4"), to_midi("E5")],
            [to_midi("G4"), to_midi("C5"), to_midi("E5")],
            [to_midi("A4"), to_midi("C5"), to_midi("F5")],
            [to_midi("G4"), to_midi("B4"), to_midi("F5")],
        ]
    if prog_id == "1645":
        return [list(item) for item in BATCH_1645]
    cells = flatten_rhythm(prog_id)
    voicings = []
    prev = None
    for _, symbol, _ in cells:
        if prev is None:
            prev = seed_voicing(symbol)
        else:
            prev = compact(voice_lead(prev, symbol))
        voicings.append(prev)
    return voicings


def shares_tone(a: str, b: str) -> bool:
    return bool(CHORD_PCS[a] & CHORD_PCS[b])


def t1_event(symbol: str, beats: float, voicing: list[int], lh: list[str]) -> dict:
    return {
        "symbol": symbol,
        "beats": beats,
        "kind": "notes",
        "lh": [hit(0, beats, lh)],
        "rh": [hit(0, beats, names(voicing))],
    }


def t2_event(symbol: str, beats: float, voicing: list[int], lh: list[str]) -> dict:
    return {
        "symbol": symbol,
        "beats": beats,
        "kind": "notes",
        "lh": [hit(0, beats, lh)],
        "rh": pulses(beats, 1.0, names(voicing)),
    }


def t3_event(symbol: str, beats: float, voicing: list[int], lh: list[str]) -> dict:
    rh_names = names(voicing)
    return {
        "symbol": symbol,
        "beats": beats,
        "kind": "notes",
        "lh": pulses(beats, 0.5, lh),
        "rh": pulses(beats, 0.5, rh_names),
    }


def t4_event(symbol: str, beats: float, voicing: list[int], next_voicing: list[int], lh: list[str]) -> dict:
    count = int(beats / 0.5)
    seq = cycle3(voicing, count)
    if count >= 2:
        passing = diatonic_between(seq[-2], next_voicing[0])
        seq[-1] = passing if passing is not None else neighbor(seq[-2], next_voicing[0])
    rh = [hit(i * 0.5, 0.5, [from_midi(midi)]) for i, midi in enumerate(seq)]
    return {"symbol": symbol, "beats": beats, "kind": "notes", "lh": [hit(0, beats, lh)], "rh": rh}


def t5_event(symbol: str, beats: float, voicing: list[int], lh: list[str]) -> dict:
    high, low, mid = voicing[-1], voicing[0], voicing[1]
    ninth = nearest(high, {NINTH_PC[symbol]})
    if ninth == high:
        ninth = nearest(low, {NINTH_PC[symbol]})
    pat = [high, ninth, mid, ninth]
    count = int(beats / 0.5)
    rh = [hit(i * 0.5, 0.5, [from_midi(pat[i % 4])]) for i in range(count)]
    return {"symbol": symbol, "beats": beats, "kind": "notes", "lh": [hit(0, beats, lh)], "rh": rh}


def t6_event(symbol: str, beats: float, voicing: list[int], next_symbol: str, next_voicing: list[int], bass: str, fifth: str) -> dict:
    top = voicing[-1]
    nb = neighbor(top, next_voicing[-1] if next_voicing else None)
    full = names(voicing)
    first = [from_midi(voicing[0])]
    second = [from_midi(voicing[1])]
    if beats >= 4:
        lh = [hit(0, beats / 2, [bass]), hit(beats / 2, beats / 2, [fifth])]
        if shares_tone(symbol, next_symbol):
            rh = [
                hit(0, 1, first),
                hit(1, 1, full),
                hit(2, 1, second),
                hit(3, 0.5, full),
                hit(3.5, 0.5, names([voicing[0], voicing[1], nb][: len(voicing)])),
            ]
        else:
            rh = [
                hit(0, 1, first),
                hit(1, 1, full),
                hit(2, 0.5, first),
                hit(2.5, 0.5, [from_midi(neighbor(voicing[0]))]),
                hit(3, 1, full),
            ]
    else:
        lh = [hit(0, beats, [bass])]
        rh = [
            hit(0, 1, first),
            hit(1, 0.5, full),
            hit(1.5, 0.5, [from_midi(nb)]),
        ]
    return {"symbol": symbol, "beats": beats, "kind": "notes", "lh": lh, "rh": rh}


def t7_event(symbol: str, beats: float, voicing: list[int], bass: str) -> dict:
    lh = pulses(beats, 1.0, [bass])
    rh = []
    if beats >= 4:
        rh = [hit(1, 1, names(voicing)), hit(3, 1, names(voicing))]
    elif beats >= 2:
        rh = [hit(1, 1, names(voicing))]
    return {"symbol": symbol, "beats": beats, "kind": "notes", "lh": lh, "rh": rh}


def t8_event(symbol: str, beats: float, voicing: list[int], root: str) -> dict:
    return {
        "symbol": symbol,
        "beats": beats,
        "kind": "notes",
        "lh": open_lh(root, beats),
        "rh": pulses(beats, 1.0, names(voicing)),
    }


def hold_lh(prog_id: str, pattern_id: str, bar_index: int, symbol: str) -> list[str]:
    walk = walking_root(prog_id, pattern_id, bar_index, symbol)
    if walk:
        return [walk]
    if pattern_id in {"T7"}:
        return [VOICINGS[symbol]["bass"]]
    if pattern_id == "T8":
        return [VOICINGS[symbol]["open"]]
    if pattern_id in {"T4", "T5", "T6"}:
        return [VOICINGS[symbol]["bass"]] if pattern_id != "T4" else VOICINGS[symbol]["lh"]
    return VOICINGS[symbol]["lh"]


WHY = {
    "T1": {
        "basic": "每个和弦只按一次，用来把和弦听清楚。基础谱换和弦时右手整块换手型，听起来像几个分开的块。",
        "why": "加花不改全音符节奏，只让换和弦时共同音留在原位，其余音就近走到下一个和弦音。",
        "theory": "共同音保留，其余声部级进。这是通行的声部连接，也和手册「换和弦时右手尽量少移动」一致。这里没有和弦外音。",
        "listen": "听换和弦那一下：右手是滑过去，还是整块跳过去。",
    },
    "T2": {
        "basic": "左右手每拍一起按，节奏清楚。基础谱换和弦时右手整块换手型，听起来像几个分开的和弦。",
        "why": "加花不改四分节奏，只让换和弦时共同音留在原位，其余音就近走到下一个和弦音。",
        "theory": "共同音保留，其余声部级进。这是通行的声部连接，也和手册「换和弦时右手尽量少移动」一致。这里没有和弦外音。",
        "listen": "听换和弦那一下：右手是滑过去，还是整块跳过去。",
    },
    "T3": {
        "basic": "左右手八分柱式推进。基础谱换和弦时右手若整块跳，密节奏会断成几截。",
        "why": "八分节奏不变，只让换和弦时共同音留下、其余音级进，推进就能接着走。",
        "theory": "共同音保留，其余声部级进。不加半音趋近，也不改左手节奏。",
        "listen": "听八分还在不在，以及换和弦时右手有没有接着走。",
    },
    "T4": {
        "basic": "右手八分分解从低到高再回来，已经在流动。基础谱每段重新起一遍，交接处容易断开。",
        "why": "在每个和弦最后一个弱拍八分，用一个经过音把本和弦送到下一和弦最近的音。",
        "theory": "经过音夹在两个和弦音之间，同向级进，放在弱拍。不用半音趋近。",
        "listen": "听最后一个弱拍：这个音是不是把这一段送到下一段，而不是停在本和弦里。",
    },
    "T5": {
        "basic": "右手高–低–中–低，已经有波浪，但音都是和弦音，色彩比较固定。",
        "why": "琶音节奏和起伏不变，只把其中一个和弦音换成该和弦的自然九度，让颜色柔一点。",
        "theory": "大九度是和弦允许的色彩音，取 C 大调自然音。属七只用大九度，不用变化九音。九音放在能从前后音级进到达的位置。",
        "listen": "听波浪还在不在，以及多出来的那一层颜色有没有改变和弦本身。",
    },
    "T6": {
        "basic": "左手根音–五音托住，右手单音与柱式交替。基础谱在交接处容易直接收住。",
        "why": "在弱拍用邻音轻轻离开一个和弦音，再回到同一个音或送到下一和弦的共同音。",
        "theory": "邻音离开一个音再回到同一个音，放在弱拍。没有共同音时，邻音在本和弦内回来，避免和下一个和弦冲突。",
        "listen": "听弱拍有没有轻轻离开再回来。换和弦时右手有没有先回到自己的音，再进入下一个和弦。",
    },
    "T7": {
        "basic": "左手每拍根音，右手第 2、4 拍点柱式，轻快，像刷弦。基础谱换和弦时右手若整块跳，反拍会断成几截。",
        "why": "反拍位置不变，只让右手换和弦时共同音留下、其余音级进，刷弦就能接着走。",
        "theory": "共同音保留，其余声部级进。强拍仍由左手根音标明和弦。不加半音趋近，也不另加 walking bass。",
        "listen": "听反拍还在不在，以及换和弦时右手有没有接着走，而不是重新砸一块。",
    },
    "T8": {
        "basic": "左手八分走根音–五音–高八度–五音，右手每拍厚柱式。基础谱换和弦时右手整块换手型。",
        "why": "左手开放低音不变，只让右手换和弦时共同音留在原位，其余音级进。",
        "theory": "共同音保留，其余声部级进。左手仍按该织体已有的 1-5-8-5，不加半音趋近。",
        "listen": "听低音宽度还在不在，以及右手换和弦是滑过去还是整块跳。",
    },
}


def left_copy(pattern_id: str, prog_id: str) -> str:
    if prog_id == "17654325" and pattern_id in {"T2", "T4"}:
        return "与基础谱相同：左手按 1–7–6–5–4–3–2–5 级进，每小节一个低音。"
    if prog_id == "17654325" and pattern_id == "T8":
        return "与基础谱相同：左手开放低音仍按下行级进的根音走 1-5-8-5。"
    return {
        "T1": "左手与基础谱相同，每个和弦保持。",
        "T2": "左手与基础谱相同，每个和弦保持。",
        "T3": "左手与基础谱相同，八分柱式。",
        "T4": "左手保持本和弦低音，与基础 T4 相同。",
        "T5": "左手保持本和弦低音，与基础 T5 相同。",
        "T6": "左手仍是根音–五音（两拍和弦则只弹根音）。",
        "T7": "左手仍每拍根音。不加 walking bass。",
        "T8": "左手仍走根音–五音–高八度–五音。",
    }[pattern_id]


def right_copy(pattern_id: str, cells: list[tuple[str, list[int]]]) -> str:
    shown = "；".join(f"{sym} {spell(mid)}" for sym, mid in cells[:4])
    extra = " …" if len(cells) > 4 else ""
    prefix = {
        "T1": "每和弦一次柱式。",
        "T2": "每拍仍按一次。",
        "T3": "八分柱式。",
        "T4": "八分分解，最后一音为经过音。",
        "T5": "仍按八分琶音走，其中一个音换成自然九度。",
        "T6": "仍是单音与柱式交替，弱拍加邻音。",
        "T7": "反拍点柱式。",
        "T8": "每拍厚柱式。",
    }[pattern_id]
    return f"{prefix} {shown}{extra}"


def notes(pattern_id: str) -> str:
    return {
        "T1": "节奏仍是全音符柱式，只改换和弦时右手怎么走。",
        "T2": "节奏仍是四分柱式，只改换和弦时右手怎么走。",
        "T3": "八分节奏不变，只改换和弦时右手怎么走。",
        "T4": "前几个八分仍是和弦音，最后一个八分是经过音。",
        "T5": "波浪还在。九音从旁边的和弦音级进进入，再级进离开。",
        "T6": "左手仍是根音–五音。邻音只出现在弱拍。",
        "T7": "左手仍每拍根音。不加 walking bass。",
        "T8": "左手开放低音不变。右手按共同音连接。",
    }[pattern_id]


def build_score(prog_id: str, pattern_id: str, pattern_name: str) -> dict:
    cells = flatten_rhythm(prog_id)
    voicings = connected_voicings(prog_id)
    events_by_bar: dict[int, list[dict]] = {}
    spelled = []
    for index, (bar_i, symbol, beats) in enumerate(cells):
        nxt_index = (index + 1) % len(cells)
        next_symbol = cells[nxt_index][1]
        voicing = voicings[index]
        next_voicing = voicings[nxt_index]
        spelled.append((symbol, voicing))
        lh = hold_lh(prog_id, pattern_id, bar_i, symbol)
        bass = VOICINGS[symbol]["bass"]
        fifth = VOICINGS[symbol]["lhFifth"]
        open_root = walking_root(prog_id, pattern_id, bar_i, symbol) or VOICINGS[symbol]["open"]
        if pattern_id == "T1":
            event = t1_event(symbol, beats, voicing, lh)
        elif pattern_id == "T2":
            event = t2_event(symbol, beats, voicing, lh)
        elif pattern_id == "T3":
            event = t3_event(symbol, beats, voicing, lh)
        elif pattern_id == "T4":
            event = t4_event(symbol, beats, voicing, next_voicing, lh)
        elif pattern_id == "T5":
            event = t5_event(symbol, beats, voicing, lh)
        elif pattern_id == "T6":
            event = t6_event(symbol, beats, voicing, next_symbol, next_voicing, bass, fifth)
        elif pattern_id == "T7":
            event = t7_event(symbol, beats, voicing, bass)
        else:
            event = t8_event(symbol, beats, voicing, open_root)
        events_by_bar.setdefault(bar_i, []).append(event)
    measures = [events_by_bar[i] for i in sorted(events_by_bar)]
    return {
        "id": f"{prog_id}-{pattern_id}-ornament",
        "scope": "progression",
        "layer": "ornament",
        "progressionId": prog_id,
        "patternId": pattern_id,
        "role": "加花",
        "title": f"{prog_id} {TITLES[pattern_id]}",
        "subtitle": f"C大调 {prog_id} / {SUBTITLES[pattern_id]}",
        "file": f"{prog_id}-{pattern_id}-ornament.musicxml",
        "note": notes(pattern_id),
        "left": left_copy(pattern_id, prog_id),
        "right": right_copy(pattern_id, spelled),
        "why": dict(WHY[pattern_id]),
        "measures": measures,
    }


def format_score(item: dict) -> str:
    blob = json.dumps(item, ensure_ascii=False, indent=2)
    return "\n".join(("    " + line if line else line) for line in blob.splitlines())


def main() -> None:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    patterns = {item["id"]: item for item in catalog["patterns"]}
    have = {
        (item["progressionId"], item["patternId"])
        for item in catalog["scores"]
        if item.get("layer") == "ornament"
    }
    new_scores = []
    for prog_id in RHYTHM:
        for pattern_id in PATTERNS:
            if (prog_id, pattern_id) in have:
                continue
            new_scores.append(build_score(prog_id, pattern_id, patterns[pattern_id]["name"]))
    if not new_scores:
        print("catalog already has every ornament")
        return
    text = CATALOG.read_text(encoding="utf-8")
    marker = "\n    }\n  ]\n}\n"
    if not text.endswith(marker) and not text.endswith(marker.rstrip("\n") + "\n"):
        # tolerate missing final newline variants
        if text.rstrip().endswith("}\n  ]\n}"):
            text = text.rstrip() + "\n"
        else:
            raise SystemExit("cannot find catalog tail")
    insertion = ",\n" + ",\n".join(format_score(item) for item in new_scores)
    if text.endswith("\n    }\n  ]\n}\n"):
        text = text[: -len("\n    }\n  ]\n}\n")] + "\n    }" + insertion + "\n  ]\n}\n"
    else:
        raise SystemExit("unexpected catalog ending")
    json.loads(text)
    CATALOG.write_text(text, encoding="utf-8")
    for item in new_scores:
        print(item["id"])
    print(f"added {len(new_scores)} ornament scores")


if __name__ == "__main__":
    main()
