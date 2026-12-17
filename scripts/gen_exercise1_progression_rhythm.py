#!/usr/bin/env python3
"""Generate 4/4 exercise-1 style rhythm SVG (4 bars × 8 eighths, classic ties)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_ROOT = ROOT / "docs" / "assets" / "images" / "rhythm" / "by-progression"

MARGIN_LEFT = 60
MARGIN_RIGHT = 30
BAR_W = 186
Y_TITLE = 30
Y_CHORD = 72
Y_X = 124
Y_LINE = 134


def bar_x0(bar_index: int) -> float:
    return MARGIN_LEFT + bar_index * BAR_W


def chord_label_x(bar_index: int) -> float:
    return bar_x0(bar_index) + BAR_W / 2 - 39


def eighth_slots(bar_index: int) -> list[float]:
    x0 = bar_x0(bar_index) + 27
    return [x0 + i * 18 for i in range(8)]


def exercise1_units() -> list[tuple[int, bool]]:
    """(bar_index, is_rest) for each eighth in 4 bars."""
    out: list[tuple[int, bool]] = []
    for bar in range(4):
        for i in range(8):
            if bar == 3 and i >= 4:
                out.append((bar, True))
            else:
                out.append((bar, False))
    return out


def tie_paths() -> str:
    return """
    <path d="M 141.0 110 Q 158.0 86 175.0 110" fill="none" stroke="#111" stroke-width="2.5" stroke-linecap="round"/>
    <path d="M 317.0 110 Q 334.0 86 351.0 110" fill="none" stroke="#111" stroke-width="2.5" stroke-linecap="round"/>
"""


def beam_lines() -> str:
    lines = [
        (77.0, 151.0),
        (165.0, 239.0),
        (253.0, 327.0),
        (341.0, 415.0),
        (449.0, 523.0),
    ]
    parts = []
    for x1, x2 in lines:
        parts.append(f'<line x1="{x1}" y1="{Y_LINE}" x2="{x2}" y2="{Y_LINE}"/>')
        parts.append(f'<line x1="{x1}" y1="{Y_LINE + 4}" x2="{x2}" y2="{Y_LINE + 4}"/>')
    return "\n    ".join(parts)


def render_four_bar(title: str, chord_labels: list[str]) -> str:
    if len(chord_labels) != 4:
        raise ValueError("need exactly 4 chord labels")
    width = MARGIN_LEFT + 4 * BAR_W + MARGIN_RIGHT
    units = exercise1_units()
    x_positions: list[float] = []
    for bar in range(4):
        x_positions.extend(eighth_slots(bar))

    chord_row = []
    for i, label in enumerate(chord_labels):
        x = chord_label_x(i)
        chord_row.append(
            f'  <text x="{x:.1f}" y="{Y_CHORD}" text-anchor="middle" font-weight="bold">{label}</text>'
        )

    x_marks = []
    rests = []
    for idx, (bar, is_rest) in enumerate(units):
        x = x_positions[idx]
        if is_rest:
            rests.append(
                f'    <text x="{x:.1f}" y="{Y_X}" font-family="Arial,sans-serif" '
                f'font-size="18" fill="#333">—</text>'
            )
        else:
            x_marks.append(f'    <text x="{x:.1f}" y="{Y_X}">X</text>')

    bar_lines = []
    for b in range(4):
        bx = bar_x0(b)
        if b > 0:
            bar_lines.append(
                f'    <line x1="{bx:.0f}" y1="52" x2="{bx:.0f}" y2="146" '
                f'stroke="#64748b" stroke-width="1.5"/>'
            )
    end_x = bar_x0(4)
    bar_lines.append(
        f'    <line x1="{MARGIN_LEFT}" y1="52" x2="{MARGIN_LEFT}" y2="146" '
        f'stroke="#64748b" stroke-width="1.5"/>'
    )
    bar_lines.append(
        f'    <line x1="{end_x:.0f}" y1="52" x2="{end_x:.0f}" y2="146" '
        f'stroke="#64748b" stroke-width="1.5"/>'
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 170" width="{width}" height="170">
<rect width="{width}" height="170" fill="#ffffff"/>
<text x="{width / 2:.1f}" y="{Y_TITLE}" text-anchor="middle" font-family="PingFang SC, Arial, sans-serif" font-size="20" font-weight="bold" fill="#2c3e50">{title}</text>

<g font-family="Arial,sans-serif" font-size="16" fill="#2c3e50">
{chr(10).join(chord_row)}
</g>

<g font-family="'Courier New',monospace" font-size="22" font-weight="bold" fill="#111" text-anchor="middle">
{chr(10).join(x_marks)}
</g>

<g font-family="Arial,sans-serif" font-size="18" fill="#333" text-anchor="middle">
{chr(10).join(rests)}
</g>

<g stroke="#111" stroke-width="2.5" stroke-linecap="round">
    {beam_lines()}
</g>

<g>
{tie_paths()}
</g>

<g stroke="#64748b">
{chr(10).join(bar_lines)}
</g>
</svg>
"""


def render_one_bar_eighths(title: str, chord_labels: list[str]) -> str:
    """One chord per bar, 8 eighths each (bars 3+ use full 8; last bar optional shorthand)."""
    n = len(chord_labels)
    width = MARGIN_LEFT + n * BAR_W + MARGIN_RIGHT
    chord_row = []
    for i, label in enumerate(chord_labels):
        x = bar_x0(i) + BAR_W / 2
        chord_row.append(
            f'  <text x="{x:.1f}" y="{Y_CHORD}" text-anchor="middle" font-weight="bold">{label}</text>'
        )

    x_marks = []
    for bar in range(n):
        for x in eighth_slots(bar):
            x_marks.append(f'    <text x="{x:.1f}" y="{Y_X}">X</text>')

    bar_lines = [
        f'    <line x1="{MARGIN_LEFT}" y1="52" x2="{MARGIN_LEFT}" y2="146" stroke="#64748b" stroke-width="1.5"/>',
        f'    <line x1="{bar_x0(n):.0f}" y1="52" x2="{bar_x0(n):.0f}" y2="146" stroke="#64748b" stroke-width="1.5"/>',
    ]
    for b in range(1, n):
        bx = bar_x0(b)
        bar_lines.append(
            f'    <line x1="{bx:.0f}" y1="52" x2="{bx:.0f}" y2="146" stroke="#64748b" stroke-width="1.5"/>'
        )

    beam_parts = []
    for bar in range(n):
        x0 = bar_x0(bar) + 17
        x1 = x0 + 74
        beam_parts.append(f'<line x1="{x0:.1f}" y1="{Y_LINE}" x2="{x1:.1f}" y2="{Y_LINE}"/>')
        beam_parts.append(
            f'<line x1="{x0:.1f}" y1="{Y_LINE + 4}" x2="{x1:.1f}" y2="{Y_LINE + 4}"/>'
        )
        x0 = bar_x0(bar) + 107
        x1 = x0 + 56
        beam_parts.append(f'<line x1="{x0:.1f}" y1="{Y_LINE}" x2="{x1:.1f}" y2="{Y_LINE}"/>')
        beam_parts.append(
            f'<line x1="{x0:.1f}" y1="{Y_LINE + 4}" x2="{x1:.1f}" y2="{Y_LINE + 4}"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 170" width="{width}" height="170">
<rect width="{width}" height="170" fill="#ffffff"/>
<text x="{width / 2:.1f}" y="{Y_TITLE}" text-anchor="middle" font-family="PingFang SC, Arial, sans-serif" font-size="18" font-weight="bold" fill="#2c3e50">{title}</text>

<g font-family="Arial,sans-serif" font-size="15" fill="#2c3e50">
{chr(10).join(chord_row)}
</g>

<g font-family="'Courier New',monospace" font-size="22" font-weight="bold" fill="#111" text-anchor="middle">
{chr(10).join(x_marks)}
</g>

<g stroke="#111" stroke-width="2.5" stroke-linecap="round">
    {chr(10).join('    ' + b for b in beam_parts)}
</g>

<g stroke="#64748b">
{chr(10).join(bar_lines)}
</g>
</svg>
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("id", choices=["1645", "1564", "4536251", "17654325"])
    args = parser.parse_args()

    configs = {
        "1645": (
            "four",
            "1645 · 叙述进行（练习1 节奏）",
            ["1maj7", "6m7", "4", "5⁷"],
        ),
        "1564": (
            "four",
            "1564 · 色彩进行（练习1 节奏）",
            ["1add9", "5⁷", "6m7", "4"],
        ),
        "4536251": (
            "multi",
            "4536251 · 抒情进行",
            ["4maj7", "5⁷", "3m7", "6m7", "2m7", "5⁷", "1maj7"],
        ),
        "17654325": (
            "multi",
            "17654325 · 下行线条",
            ["1maj7", "5⁷/7", "6m7", "5⁷", "4maj7", "3m7", "2m7", "5⁷"],
        ),
    }
    kind, title, labels = configs[args.id]
    svg = render_four_bar(title, labels) if kind == "four" else render_one_bar_eighths(title, labels)
    dest = OUT_ROOT / args.id / "rhythm.svg"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(svg, encoding="utf-8")
    print(f"wrote {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())