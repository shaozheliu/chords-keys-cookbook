"""Load docs/materials/rhythm/.../score.yaml → render_rhythm_score_v2 bars_spec."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from _paths import repo_root


def _parse_minimal_yaml(text: str) -> dict[str, Any]:
    """无 PyYAML 时解析本仓库 rhythm-score 子集（勿用于通用 YAML）。"""
    import json
    import re

    lines = text.splitlines()
    root: dict[str, Any] = {}
    stack: list[tuple[Any, int]] = [(root, -1)]
    key_stack: list[str | None] = [None]

    def current_container() -> Any:
        return stack[-1][0]

    for raw in lines:
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        while len(stack) > 1 and indent <= stack[-1][1]:
            stack.pop()
            key_stack.pop()

        if line.startswith("- {"):
            item: dict[str, Any] = {}
            m_beat = re.search(r"beat:\s*(\d+)", line)
            m_text = re.search(r'text:\s*"([^"]+)"', line)
            if m_beat:
                item["beat"] = int(m_beat.group(1))
            if m_text:
                item["text"] = m_text.group(1)
            lst = current_container()
            if not isinstance(lst, list):
                raise ValueError(f"expected list for line: {raw}")
            lst.append(item)
            continue

        if line.startswith("- "):
            val = line[2:].strip().strip('"')
            lst = current_container()
            if not isinstance(lst, list):
                raise ValueError(f"expected list: {raw}")
            if val.startswith("{") and val.endswith("}"):
                item = {}
                m_beat = re.search(r"beat:\s*(\d+)", val)
                m_text = re.search(r'text:\s*"([^"]+)"', val)
                if m_beat:
                    item["beat"] = int(m_beat.group(1))
                if m_text:
                    item["text"] = m_text.group(1)
                lst.append(item)
            else:
                lst.append(val)
            continue

        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        key = key.strip()
        rest = rest.strip()

        if rest == "":
            list_keys = {"bars", "beats", "chord_holds", "chords", "ties", "rests"}
            child: Any = [] if key in list_keys else {}
            cont = current_container()
            if isinstance(cont, dict):
                cont[key] = child
            stack.append((child, indent))
            key_stack.append(key)
            continue

        if rest.startswith("[") and rest.endswith("]"):
            inner = rest[1:-1].strip()
            if not inner:
                val: Any = []
            elif "[" in rest and "]" in rest:
                val = json.loads(rest.replace("'", '"'))
            else:
                parts = [p.strip() for p in inner.split(",") if p.strip()]
                val = []
                for p in parts:
                    if p.isdigit():
                        val.append(int(p))
                    else:
                        val.append(p.strip('"'))
            current_container()[key] = val
            continue

        current_container()[key] = rest.strip('"')

    return root


def load_score(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(text)
    except ImportError:
        data = _parse_minimal_yaml(text)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be mapping")
    return data


def bars_spec_from_score(data: dict[str, Any]) -> tuple[str, str, list[dict], int]:
    title = str(data.get("title", "节奏型"))
    layout = data.get("layout", "v2")
    if layout != "v2":
        raise ValueError("only layout v2 is supported")
    if data.get("output_relative"):
        rel = str(data["output_relative"])
    else:
        out = data.get("output") or {}
        subdir = str(out.get("subdir") or out.get("basename") or "rhythm")
        rel = str(out.get("relative") or f"{subdir}/rhythm.svg")

    bars_in = data.get("bars") or []
    spec: list[dict] = []
    for bar in bars_in:
        chords_raw = bar.get("chords") or []
        chords: list[tuple[int, str]] = []
        for c in chords_raw:
            if isinstance(c, dict):
                chords.append((int(c["beat"]), str(c["text"])))
            else:
                raise ValueError(f"chord entry: {c}")
        holds = bar.get("chord_holds") or []
        beats = bar.get("beats") or []
        ties_in = bar.get("ties") or []
        ties: list[tuple[int, int]] = []
        for t in ties_in:
            if isinstance(t, (list, tuple)) and len(t) == 2:
                ties.append((int(t[0]), int(t[1])))
        entry: dict[str, Any] = {
            "chords": chords,
            "beats": beats,
            "ties": ties,
        }
        if holds:
            entry["chord_holds"] = [int(h) for h in holds]
        for optional in ("rests",):
            if optional in bar:
                entry[optional] = bar[optional]
        spec.append(entry)
    bars_per_row = int(data.get("bars_per_row") or 4)
    return title, rel, spec, bars_per_row


def score_path_for_progression(progression_id: str) -> Path:
    return (
        repo_root()
        / "docs"
        / "materials"
        / "rhythm"
        / "by-progression"
        / progression_id
        / "score.yaml"
    )


def load_progression_score(progression_id: str) -> tuple[str, str, list[dict]]:
    path = score_path_for_progression(progression_id)
    if not path.is_file():
        raise FileNotFoundError(path)
    data = load_score(path)
    schema = data.get("schema", "")
    if schema and "rhythm-score/1" not in str(schema):
        raise ValueError(f"{path}: unsupported schema {schema}")
    return bars_spec_from_score(data)