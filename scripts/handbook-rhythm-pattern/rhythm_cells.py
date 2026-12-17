"""展开 docs/materials/rhythm/cells/canon.yaml 单拍型 → 小节 flat unit（layout v2）。"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml


@lru_cache
def canon_cell_labels() -> dict[str, str]:
    path = Path(__file__).resolve().parents[2] / "docs/materials/rhythm/cells/canon.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    cells = data.get("cells") or {}
    return {str(k): str(v.get("label", k)) for k, v in cells.items()}


_CELL_ALIASES = {
    "q": "quarter",
    "r": "rest",
    "t3": "triplet",
}

# 本产品不提供「一拍三个八分」类拍型（易与二连八分、十六分组合混淆）
_REJECTED_CELL_IDS = frozenset(
    {
        "triplet-eighth",
        "8t3",
        "three-eighth",
        "eighth-x3",
        "three-eighths",
    }
)


def normalize_cell_id(cell_id: str) -> str:
    if cell_id in _REJECTED_CELL_IDS:
        raise ValueError(
            f"rhythm cell {cell_id!r} 已废弃：本手册无「三个八分」组合，请用 triplet（三连音 / t3）"
        )
    return _CELL_ALIASES.get(cell_id, cell_id)


def cell_label(cell_id: str) -> str:
    """canon 中文俗称；整拍休止为「休」。"""
    cid = normalize_cell_id(cell_id)
    if cid == "rest":
        return "休"
    return canon_cell_labels().get(cid, cell_id)


def _base(beat_1based: int) -> int:
    return (beat_1based - 1) * 4


def expand_beat(cell_id: str, beat_1based: int) -> dict[str, Any]:
    """返回 xs / underlines / quarters / rest_beats / dots / triplet_beats（附点位置 unit）。"""
    cell_id = normalize_cell_id(cell_id)
    b = _base(beat_1based)
    out: dict[str, Any] = {
        "xs": [],
        "underlines": [],
        "quarters": [],
        "rest_beats": [],
        "dots": [],
        "triplet_beats": [],
    }

    if cell_id == "quarter":
        out["quarters"] = [beat_1based]
        return out
    if cell_id == "rest":
        out["rest_beats"] = [beat_1based]
        return out

    if cell_id == "triplet":
        out["triplet_beats"] = [beat_1based]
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
        "triplet_beats": [],
    }
    for s in specs:
        for key in merged:
            merged[key].extend(s.get(key, []))
    return merged