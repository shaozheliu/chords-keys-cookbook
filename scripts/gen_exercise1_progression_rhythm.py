#!/usr/bin/env python3
"""兼容入口：转调 handbook-rhythm-pattern 构建（勿在此手写 SVG）。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_BUILD = ROOT / "scripts" / "handbook-rhythm-pattern" / "build_rhythm_patterns.py"

PROGRESSIONS = ("1645", "1564", "4536251", "17654325")


def main() -> int:
    if len(sys.argv) < 2:
        print(
            "Usage: gen_exercise1_progression_rhythm.py <id|all>\n"
            f"Use skill build via: python {SKILL_BUILD} <target|all>",
            file=sys.stderr,
        )
        return 1
    arg = sys.argv[1].strip()
    if arg == "all":
        target = "all"
    elif arg in PROGRESSIONS:
        target = arg
    else:
        print(f"Unknown id: {arg}", file=sys.stderr)
        return 1
    if not SKILL_BUILD.is_file():
        print(f"Missing skill build: {SKILL_BUILD}", file=sys.stderr)
        return 1
    subprocess.run(
        [sys.executable, str(SKILL_BUILD), target],
        cwd=str(ROOT),
        check=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())