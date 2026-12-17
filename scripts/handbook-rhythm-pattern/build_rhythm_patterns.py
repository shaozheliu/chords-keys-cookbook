#!/usr/bin/env python3
"""节奏型 SVG 批量入口（rhythm-score/1 + layout v2）。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SKILL_SCRIPTS = Path(__file__).resolve().parent
PYTHON = sys.executable

FROM_SCORE = (
    "1645",
    "1564",
    "4536251",
    "17654325",
    "2516251",
)

ALL_ORDER = ["exercise-1", *FROM_SCORE]


def _run(script: str, *args: str) -> None:
    cmd = [PYTHON, str(SKILL_SCRIPTS / script), *args]
    subprocess.run(cmd, cwd=str(SKILL_SCRIPTS), check=True)


def main() -> None:
    if len(sys.argv) < 2:
        print(
            "Usage: build_rhythm_patterns.py <target|all>\n"
            "Targets: " + ", ".join(ALL_ORDER),
            file=sys.stderr,
        )
        sys.exit(1)

    arg = sys.argv[1].strip().lower()
    if arg == "all":
        keys = ALL_ORDER
    elif arg in ALL_ORDER:
        keys = [arg]
    else:
        print(f"Unknown target: {arg}", file=sys.stderr)
        sys.exit(1)

    for key in keys:
        if key == "exercise-1":
            _run("gen_rhythm_patterns.py", "exercise-1")
        else:
            _run("gen_progression_from_score.py", key)


if __name__ == "__main__":
    main()