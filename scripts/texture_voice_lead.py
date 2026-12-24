#!/usr/bin/env python3
"""织体练习换和弦声部：就近连接，禁止四部同向。

就近连接：共同音留在原位，其余声部走到最近的和弦音。
四部同向：低音 + 右手三声部不得同时全上或同时全下。两声部同向可以。
这不是禁止平行五度/八度。

右手固定三声部、由低到高，供 T1–T8 共用同一套和弦骨架。
"""

from __future__ import annotations

import itertools
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _basic():
    from fill_basic_texture_catalog import RHYTHM, VOICINGS
    return RHYTHM, VOICINGS

PC = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4,
    "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9,
    "A#": 10, "Bb": 10, "B": 11,
}
PC_NAME = {
    0: "C", 1: "C#", 2: "D", 3: "Eb", 4: "E", 5: "F",
    6: "F#", 7: "G", 8: "Ab", 9: "A", 10: "Bb", 11: "B",
}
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

# 1645 加花层已公布的右手骨架：就近连接，且各低音变体都没有四部同向。
PINNED_1645 = (
    ["G4", "B4", "E5"],
    ["G4", "C5", "E5"],
    ["A4", "C5", "F5"],
    ["G4", "B4", "F5"],
)

WALK_T2 = ["C3", "B2", "A2", "G2", "F2", "E2", "D2", "G2"]
WALK_T8 = ["C2", "B1", "A1", "G1", "F1", "E2", "D2", "G2"]

RH_LOW, RH_HIGH = 53, 88  # F3–E6


def to_midi(name: str) -> int:
    match = re.match(r"^([A-G][#b]?)(-?\d+)$", name)
    if not match:
        raise ValueError(name)
    return PC[match.group(1)] + (int(match.group(2)) + 1) * 12


def from_midi(midi: int) -> str:
    return f"{PC_NAME[midi % 12]}{midi // 12 - 1}"


def names(midis: list[int]) -> list[str]:
    return [from_midi(m) for m in midis]


def flatten_rhythm(prog_id: str) -> list[tuple[int, str, float]]:
    rhythm, _ = _basic()
    out = []
    for bar_i, bar in enumerate(rhythm[prog_id]):
        for symbol, beats in bar:
            out.append((bar_i, symbol, float(beats)))
    return out


def direction(a: int, b: int) -> int:
    if a == b:
        return 0
    return 1 if b > a else -1


def four_part_same_direction(bass_a: int, bass_b: int, rh_a: list[int], rh_b: list[int]) -> bool:
    """True when all four voices rise, or all four fall. Held tones break 四部同向."""
    dirs = [direction(bass_a, bass_b), *(direction(a, b) for a, b in zip(rh_a, rh_b))]
    if len(dirs) != 4 or any(d == 0 for d in dirs):
        return False
    return all(d == dirs[0] for d in dirs)


def seed_voicing(symbol: str) -> list[int]:
    _, voicings = _basic()
    out = []
    seen = set()
    for pitch in voicings[symbol]["rh"]:
        midi = to_midi(pitch)
        pc = midi % 12
        if pc in seen:
            continue
        seen.add(pc)
        out.append(midi)
        if len(out) == 3:
            break
    return sorted(out)


def canonical_bass(symbol: str) -> int:
    _, voicings = _basic()
    return to_midi(voicings[symbol]["bass"])


def open_bass_midi(symbol: str) -> int:
    _, voicings = _basic()
    return to_midi(voicings[symbol]["open"])


def bass_variants(prog_id: str) -> dict[str, list[int]]:
    symbols = [sym for _, sym, _ in flatten_rhythm(prog_id)]
    variants = {
        "canonical": [canonical_bass(sym) for sym in symbols],
        "open": [open_bass_midi(sym) for sym in symbols],
    }
    if prog_id == "17654325":
        variants["walk_t2"] = [to_midi(pitch) for pitch in WALK_T2]
        variants["walk_t8"] = [to_midi(pitch) for pitch in WALK_T8]
    return variants


def pitch_options(midi: int, pcs: set[int], limit: int = 5) -> list[int]:
    found: list[int] = []
    for delta in range(0, 25):
        signs = (0,) if delta == 0 else (-1, 1)
        for sign in signs:
            cand = midi + sign * delta
            if not (RH_LOW <= cand <= RH_HIGH):
                continue
            if cand % 12 not in pcs or cand in found:
                continue
            found.append(cand)
            if len(found) >= limit:
                return found
    return found


def motion_cost(prev: list[int], nxt: list[int]) -> tuple[int, int, int]:
    held = sum(1 for a, b in zip(prev, nxt) if a == b)
    leaps = sum(abs(a - b) for a, b in zip(prev, nxt))
    span = max(nxt) - min(nxt)
    return (-held, leaps, span)


def illegal_four_part(prev_rh: list[int], nxt: list[int], prev_basses: dict[str, int], next_basses: dict[str, int]) -> bool:
    return any(
        four_part_same_direction(prev_basses[name], next_basses[name], prev_rh, nxt)
        for name in prev_basses
    )


def voicing_candidates(prev: list[int], symbol: str) -> list[list[int]]:
    pcs = set(CHORD_PCS[symbol])
    options = [pitch_options(midi, pcs, limit=6) for midi in prev]
    found: list[list[int]] = []
    seen: set[tuple[int, int, int]] = set()
    for combo in itertools.product(*options):
        if len({midi % 12 for midi in combo}) < 3:
            continue
        ordered = tuple(sorted(combo))
        if ordered in seen:
            continue
        seen.add(ordered)
        found.append(list(ordered))
    found.sort(key=lambda nxt: motion_cost(prev, nxt))
    return found


def lead_voicing(
    prev_rh: list[int],
    symbol: str,
    prev_basses: dict[str, int],
    next_basses: dict[str, int],
) -> list[int]:
    cands = voicing_candidates(prev_rh, symbol)
    for nxt in cands:
        if not illegal_four_part(prev_rh, nxt, prev_basses, next_basses):
            return nxt
    return cands[0] if cands else list(prev_rh)


def slice_basses(variants: dict[str, list[int]], index: int) -> dict[str, int]:
    return {name: seq[index] for name, seq in variants.items()}


def connected_voicings(prog_id: str) -> list[list[int]]:
    if prog_id == "1645":
        return [[to_midi(pitch) for pitch in chord] for chord in PINNED_1645]
    cells = flatten_rhythm(prog_id)
    variants = bass_variants(prog_id)
    voicings: list[list[int]] = []
    for index, (_, symbol, _) in enumerate(cells):
        if index == 0:
            voicings.append(seed_voicing(symbol))
            continue
        voicings.append(
            lead_voicing(
                voicings[-1],
                symbol,
                slice_basses(variants, index - 1),
                slice_basses(variants, index),
            )
        )
    if len(voicings) >= 2:
        wrap_ok = not illegal_four_part(
            voicings[-1],
            voicings[0],
            slice_basses(variants, len(voicings) - 1),
            slice_basses(variants, 0),
        )
        if not wrap_ok:
            last_symbol = cells[-1][1]
            for nxt in voicing_candidates(voicings[-2], last_symbol):
                if illegal_four_part(
                    voicings[-2], nxt, slice_basses(variants, len(voicings) - 2), slice_basses(variants, len(voicings) - 1)
                ):
                    continue
                if illegal_four_part(
                    nxt, voicings[0], slice_basses(variants, len(voicings) - 1), slice_basses(variants, 0)
                ):
                    continue
                voicings[-1] = nxt
                break
    return voicings


def rh_names_for(prog_id: str) -> list[list[str]]:
    return [names(voicing) for voicing in connected_voicings(prog_id)]
