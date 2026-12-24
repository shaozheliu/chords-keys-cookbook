#!/usr/bin/env python3
"""从 docs/data/chords.json 批量生成和弦库卡片键盘图。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from piano_svg import CARD_HERO, CARD_LIST, write_card_svg

ROOT = Path(__file__).resolve().parent.parent
CHORDS_JSON = ROOT / "docs" / "data" / "chords.json"
KEYS = ROOT / "docs" / "assets" / "images" / "cards"


def chord_slug(chord: dict, tonic: str, tonic_slug_map: dict) -> str:
    tonic_slug = tonic_slug_map.get(tonic) or str(tonic).lower()
    suffix = chord["suffix"]
    sep = "-" if suffix in ("major", "minor", "7sus4") else ""
    return f"{tonic_slug}{sep}{suffix}"


def pitches(tonic: str, intervals: list[int], tonic_pc: dict) -> set[int]:
    pcs = {(tonic_pc[tonic] + i) % 12 for i in intervals}
    return {p for p in range(60, 82) if p % 12 in pcs}


def main() -> None:
    data = json.loads(CHORDS_JSON.read_text(encoding="utf-8"))
    list_w, list_h = CARD_LIST
    hero_w, hero_h = CARD_HERO
    count = 0
    for chord in data["chords"]:
        for tonic in data["tonics"]:
            slug = chord_slug(chord, tonic, data["tonicSlugMap"])
            notes = pitches(tonic, chord["intervals"], data["tonicPc"])
            write_card_svg(KEYS / f"{slug}-list.svg", list_w, list_h, notes)
            write_card_svg(KEYS / f"{slug}-hero.svg", hero_w, hero_h, notes)
            count += 2
    print(f"wrote {count} card svgs to {KEYS}")


if __name__ == "__main__":
    main()
