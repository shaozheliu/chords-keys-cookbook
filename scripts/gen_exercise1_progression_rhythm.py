#!/usr/bin/env python3
"""
级数节奏型 X 谱（4/4）：每和弦一小节，每小节 8 个八分音符 + 第 4–5 个音连音线。
版式对齐 docs/assets/images/rhythm/by-progression/m7-turnaround/C-rhythm.svg
"""

from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_ROOT = ROOT / "docs" / "assets" / "images" / "rhythm" / "by-progression"

# layout v2 等效常量（与教材生成图一致）
MARGIN_LEFT = 60
BAR_W = 352
MARGIN_RIGHT = 30
HEIGHT = 170

Y_TITLE = 30
Y_CHORD = 72
Y_X = 124
Y_BEAM = 134

EIGHTH_INSET = 11
EIGHTH_STEP = 44
BEAM_PAD = 9

COL_BG = "#ffffff"
COL_TITLE = "#1e293b"
COL_CHORD = "#334155"
COL_MUTED = "#94a3b8"
COL_X = "#0f172a"
COL_BAR = "#0f172a"
COL_TIE = "#c0392b"


def bar_x0(bar_index: int) -> int:
    return MARGIN_LEFT + bar_index * BAR_W


def eighth_x(bar_index: int, slot: int) -> float:
    return bar_x0(bar_index) + EIGHTH_INSET + slot * EIGHTH_STEP


def total_width(num_bars: int) -> int:
    return bar_x0(num_bars) + MARGIN_RIGHT


def beam_pair(bar_index: int, slot_even: int) -> tuple[float, float]:
    """一道下划线连接相邻两个八分（slot_even 与 slot_even+1）。"""
    x_a = eighth_x(bar_index, slot_even)
    x_b = eighth_x(bar_index, slot_even + 1)
    return x_a - BEAM_PAD, x_b + BEAM_PAD


def tie_path(bar_index: int) -> str:
    """第 4、5 个八分之间的红色连音弧线（跨拍 2& → 3）。"""
    x1 = eighth_x(bar_index, 3)
    x2 = eighth_x(bar_index, 4)
    cx = (x1 + x2) / 2
    return (
        f'M {x1:.1f} 108 Q {cx:.1f} 96 {x2:.1f} 108'
    )


def render(title: str, chord_labels: list[str]) -> str:
    n = len(chord_labels)
    w = total_width(n)

    title_esc = html.escape(title)
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {HEIGHT}" width="{w}" height="{HEIGHT}">',
        f'<rect width="{w}" height="{HEIGHT}" fill="{COL_BG}"/>',
        f'<text x="{w / 2:.1f}" y="{Y_TITLE}" text-anchor="middle" '
        f'font-family="PingFang SC, Arial, sans-serif" font-size="18" font-weight="600" fill="{COL_TITLE}">'
        f"{title_esc}</text>",
        "",
        f'<g font-family="PingFang SC, Arial, sans-serif" font-size="16" fill="{COL_CHORD}">',
    ]

    for b, label in enumerate(chord_labels):
        bx = bar_x0(b)
        parts.append(
            f'  <text x="{bx + 10}" y="{Y_CHORD}" font-weight="600">'
            f"{html.escape(label)}</text>"
        )
        for k in (1, 2, 3):
            cx = bx + 88 * k + 44
            parts.append(
                f'  <text x="{cx:.1f}" y="{Y_CHORD}" text-anchor="middle" fill="{COL_MUTED}">—</text>'
            )

    parts.append("</g>")
    parts.append("")

    parts.append(
        f'<g font-family="ui-monospace, Menlo, monospace" font-size="20" font-weight="700" '
        f'fill="{COL_X}" text-anchor="middle">'
    )
    for b in range(n):
        for s in range(8):
            x = eighth_x(b, s)
            parts.append(f'  <text x="{x:.1f}" y="{Y_X}">X</text>')
    parts.append("</g>")
    parts.append("")

    parts.append('<g stroke="#111" stroke-width="2.5" stroke-linecap="round">')
    for b in range(n):
        for s in (0, 2, 4, 6):
            x1, x2 = beam_pair(b, s)
            parts.append(f'  <line x1="{x1:.1f}" y1="{Y_BEAM}" x2="{x2:.1f}" y2="{Y_BEAM}"/>')
    parts.append("</g>")
    parts.append("")

    parts.append(f'<g fill="none" stroke="{COL_TIE}" stroke-width="2.5" stroke-linecap="round">')
    for b in range(n):
        parts.append(f'  <path d="{tie_path(b)}"/>')
    parts.append("</g>")
    parts.append("")

    parts.append(f'<g stroke="{COL_BAR}">')
    parts.append(
        f'  <line x1="{MARGIN_LEFT}" y1="48" x2="{MARGIN_LEFT}" y2="148" stroke-width="1.5"/>'
    )
    for b in range(1, n + 1):
        x = bar_x0(b)
        parts.append(f'  <line x1="{x}" y1="48" x2="{x}" y2="148" stroke-width="1.5"/>')
    end = bar_x0(n)
    parts.append(f'  <line x1="{end + 7}" y1="48" x2="{end + 7}" y2="148" stroke-width="4"/>')
    parts.append("</g>")
    parts.append("</svg>")
    return "\n".join(parts)


CONFIGS = {
    "1645": ("1645 · 叙述进行（4/4）", ["1maj7", "6m7", "4", "5⁷"]),
    "1564": ("1564 · 色彩进行（4/4）", ["1add9", "5⁷", "6m7", "4"]),
    "4536251": (
        "4536251 · 抒情进行（4/4）",
        ["4maj7", "5⁷", "3m7", "6m7", "2m7", "5⁷", "1maj7"],
    ),
    "17654325": (
        "17654325 · 下行线条（4/4）",
        ["1maj7", "5⁷/7", "6m7", "5⁷", "4maj7", "3m7", "2m7", "5⁷"],
    ),
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("id", choices=list(CONFIGS.keys()))
    args = parser.parse_args()
    title, labels = CONFIGS[args.id]
    dest = OUT_ROOT / args.id / "rhythm.svg"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(render(title, labels), encoding="utf-8")
    print(f"wrote {dest} ({len(labels)} bars, w={total_width(len(labels))})")
    return 0


if __name__ == "__main__":
    sys.exit(main())