#!/usr/bin/env python3
"""2516251 → materials/.../2516251/score.yaml（rhythm-score/1）。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SKILL_SCRIPTS = Path(__file__).resolve().parent


def main() -> None:
    subprocess.run(
        [sys.executable, str(SKILL_SCRIPTS / "gen_progression_from_score.py"), "2516251"],
        cwd=str(SKILL_SCRIPTS),
        check=True,
    )


if __name__ == "__main__":
    main()