"""展开 docs/materials/rhythm/cells/canon.yaml 单拍型 → 小节 flat unit（layout v2）。"""

from __future__ import annotations

from typing import Any


def _base(beat_1based: int) -> int:
    return (beat_1based - 1) * 4


def expand_beat(cell_id: str, beat_1based: int) -> dict[str, Any]:
    """返回 xs / underlines / quarters / rest_beats / dots（附点位置 unit）。"""
    b = _base(beat_1based)
    out: dict[str, Any] = {
        "xs": [],
        "underlines": [],
        "quarters": [],
        "rest_beats": [],
        "dots": [],
    }

    if cell_id in ("quarter", "q"):
        out["quarters"] = [beat_1based]
        return out
    if cell_id in ("rest", "r"):
        out["rest_beats"] = [beat_1based]
        return out

    if cell_id == "two-eighth":
        out["xs"] = [b + 0, b + 2]
        out["underlines"] = [(1, b + 0, b + 2)]
    elif cell_id == "two-sixteenth-eighth":
        out["xs"] = [b + 0, b + 1, b + 2]
        out["underlines"] = [(2, b + 0, b + 1), (1, b + 2, b + 2)]
    elif cell_id == "eighth-two-sixteenth":
        out["xs"] = [b + 0, b + 2, b + 3]
        out["underlines"] = [(1, b + 0, b + 1), (2, b + 2, b + 3)]
    elif cell_id == "four-sixteenth":
        out["xs"] = [b + 0, b + 1, b + 2, b + 3]
        out["underlines"] = [(2, b + 0, b + 3)]
    elif cell_id == "four-sixteenth-fast":
        out["xs"] = [b + 0, b + 1, b + 2, b + 3]
        out["underlines"] = [(3, b + 0, b + 3)]
    elif cell_id == "dotted-eighth-sixteenth":
        out["xs"] = [b + 0, b + 3]
        out["underlines"] = [(1, b + 0, b + 1), (2, b + 3, b + 3)]
        out["dots"] = [b + 0]
    elif cell_id == "sixteenth-dotted-eighth":
        out["xs"] = [b + 0, b + 2]
        out["underlines"] = [(2, b + 0, b + 0), (1, b + 2, b + 3)]
        out["dots"] = [b + 2]
    elif cell_id == "sync-small":
        out["xs"] = [b + 0, b + 1, b + 3]
        out["underlines"] = [(2, b + 0, b + 0), (1, b + 1, b + 1), (2, b + 3, b + 3)]
    else:
        raise ValueError(f"unknown rhythm cell: {cell_id}")

    return out


def merge_beat_specs(specs: list[dict[str, Any]]) -> dict[str, Any]:
    merged: dict[str, Any] = {
        "xs": [],
        "underlines": [],
        "quarters": [],
        "rest_beats": [],
        "dots": [],
    }
    for s in specs:
        for key in merged:
            merged[key].extend(s.get(key, []))
    return merged