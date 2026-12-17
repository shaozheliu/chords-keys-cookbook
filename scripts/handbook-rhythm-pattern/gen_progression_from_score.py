#!/usr/bin/env python3
"""从 docs/materials/rhythm/by-progression/<id>/score.yaml 编译 rhythm.svg。"""

from __future__ import annotations

import sys

from gen_rhythm_patterns import render_rhythm_score_v2
from rhythm_score_loader import load_progression_score

PROGRESSION_IDS = ("1645", "1564", "4536251", "17654325", "2516251")


def main() -> None:
    if len(sys.argv) < 2:
        print(
            "Usage: gen_progression_from_score.py <id|all>\n"
            f"Ids: {', '.join(PROGRESSION_IDS)}",
            file=sys.stderr,
        )
        sys.exit(1)
    arg = sys.argv[1].strip()
    ids = list(PROGRESSION_IDS) if arg.lower() == "all" else [arg]
    for pid in ids:
        title, outfile, bars, bars_per_row = load_progression_score(pid)
        render_rhythm_score_v2(title, outfile, bars, bars_per_row=bars_per_row)
        print(f"{pid} OK → {outfile}")


if __name__ == "__main__":
    main()