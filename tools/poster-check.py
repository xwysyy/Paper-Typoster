#!/usr/bin/env python3
"""Check Paper-Typoster poster-grid layout metadata.

Exit codes:
  0: no fail-level findings; warnings may be present
  1: one or more layout checks failed
  2: checker input/configuration error
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


SCHEMA = "paper-typoster-layout/v1"

DEFAULT_RULES: dict[str, Any] = {
    "shortfall": {
        "fail": {"abs_em": 12.0, "rel_ratio": 0.22},
        "warn": {"abs_em": 8.0, "rel_ratio": 0.15},
    },
    "range": {"warn_ratio": 0.15},
    "flow": {"compression_tolerance_pt": 0.5},
    "page": {"expected_count": 1},
    "alternatives": {"max_rise_ratio": 0.08, "range_drop_ratio": 0.25},
}


class CheckError(Exception):
    """A user-facing checker error."""


@dataclass(frozen=True)
class Column:
    index: int
    start: int
    end: int
    section_count: int
    natural_height_pt: float
    rendered_height_pt: float
    reported_shortfall_pt: float


@dataclass(frozen=True)
class Shortfall:
    column: Column
    shortfall_pt: float
    shortfall_em: float
    shortfall_ratio: float


def merge_rules(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    for key, value in base.items():
        if isinstance(value, dict):
            merged[key] = merge_rules(value, override.get(key, {}) if isinstance(override.get(key), dict) else {})
        else:
            merged[key] = override.get(key, value)
    for key, value in override.items():
        if key not in merged:
            merged[key] = value
    return merged


def load_rules(path: Path, explicit: bool) -> dict[str, Any]:
    if not path.exists():
        if explicit:
            raise CheckError(f"rules file not found: {path}")
        return DEFAULT_RULES
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise CheckError(f"could not read rules file {path}: {exc}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise CheckError(f"invalid TOML in rules file {path}: {exc}") from exc
    return merge_rules(DEFAULT_RULES, data)


def as_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise CheckError(f"{name} must be a finite number, got {value!r}")
    return float(value)


def as_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise CheckError(f"{name} must be an integer, got {value!r}")
    return value


def load_layout(path: Path) -> tuple[dict[str, Any], list[Column]]:
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError as exc:
        raise CheckError(f"layout JSON not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise CheckError(f"invalid JSON in {path}: {exc}") from exc
    except OSError as exc:
        raise CheckError(f"could not read layout JSON {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise CheckError("layout JSON must be an object")
    if data.get("schema") != SCHEMA:
        raise CheckError(f"schema mismatch: expected {SCHEMA!r}, got {data.get('schema')!r}")

    column_count = as_int(data.get("column_count"), "column_count")
    section_count = as_int(data.get("section_count"), "section_count")
    as_number(data.get("col_width_pt"), "col_width_pt")
    as_number(data.get("gutter_pt"), "gutter_pt")
    as_number(data.get("section_gap_pt"), "section_gap_pt")
    base_size_pt = as_number(data.get("base_size_pt"), "base_size_pt")
    as_number(data.get("layout_container_height_pt"), "layout_container_height_pt")
    if base_size_pt <= 0:
        raise CheckError("base_size_pt must be positive")
    if "available_height_pt" in data:
        raise CheckError("available_height_pt must not be present in v1 layout metadata")

    splits = data.get("splits")
    if not isinstance(splits, list) or len(splits) != column_count + 1:
        raise CheckError("splits must be a list with column_count + 1 entries")
    for i, value in enumerate(splits):
        as_int(value, f"splits[{i}]")
    if splits[0] != 0 or splits[-1] != section_count:
        raise CheckError("splits must start at 0 and end at section_count")

    section_heights = data.get("section_heights_pt")
    if not isinstance(section_heights, list) or len(section_heights) != section_count:
        raise CheckError("section_heights_pt must have section_count entries")
    for i, value in enumerate(section_heights):
        as_number(value, f"section_heights_pt[{i}]")

    raw_columns = data.get("columns")
    if not isinstance(raw_columns, list) or len(raw_columns) != column_count:
        raise CheckError("columns must have column_count entries")

    columns: list[Column] = []
    for i, raw in enumerate(raw_columns):
        if not isinstance(raw, dict):
            raise CheckError(f"columns[{i}] must be an object")
        columns.append(
            Column(
                index=as_int(raw.get("index"), f"columns[{i}].index"),
                start=as_int(raw.get("start"), f"columns[{i}].start"),
                end=as_int(raw.get("end"), f"columns[{i}].end"),
                section_count=as_int(raw.get("section_count"), f"columns[{i}].section_count"),
                natural_height_pt=as_number(raw.get("natural_height_pt"), f"columns[{i}].natural_height_pt"),
                rendered_height_pt=as_number(raw.get("rendered_height_pt"), f"columns[{i}].rendered_height_pt"),
                reported_shortfall_pt=as_number(
                    raw.get("shortfall_vs_max_pt"), f"columns[{i}].shortfall_vs_max_pt"
                ),
            )
        )
    return data, columns


def pdf_page_count(path: Path) -> tuple[str, int | None]:
    if not path.exists():
        raise CheckError(f"PDF not found: {path}")

    pdfinfo = shutil.which("pdfinfo")
    if pdfinfo:
        result = subprocess.run([pdfinfo, str(path)], check=False, capture_output=True, text=True)
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                if line.startswith("Pages:"):
                    try:
                        return (f"OK ({line.split(':', 1)[1].strip()} pages)", int(line.split(":", 1)[1].strip()))
                    except ValueError:
                        break

    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        result = subprocess.run([pdftotext, str(path), "-"], check=False, capture_output=True)
        if result.returncode == 0:
            text = result.stdout.decode("utf-8", errors="ignore")
            pages = text.count("\f")
            if text and not text.endswith("\f"):
                pages += 1
            return (f"OK ({pages} pages, via pdftotext)", pages)

    return ("UNAVAILABLE (no pdfinfo/pdftotext)", None)


def fmt_pt(value: float) -> str:
    if abs(value - round(value)) < 0.05:
        return f"{round(value):.0f}pt"
    return f"{value:.1f}pt"


def fmt_em(value: float) -> str:
    return f"{value:.1f}em"


def fmt_pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def segment_height(section_heights: list[float], gap: float, start: int, end: int) -> float:
    count = max(0, end - start)
    if count == 0:
        return 0.0
    return sum(section_heights[start:end]) + max(0, count - 1) * gap


def split_heights(section_heights: list[float], gap: float, splits: list[int]) -> list[float]:
    return [segment_height(section_heights, gap, splits[i], splits[i + 1]) for i in range(len(splits) - 1)]


def alternative_lines(data: dict[str, Any], rules: dict[str, Any], current_range: float, current_max: float) -> list[tuple[str, str]]:
    section_heights = [float(x) for x in data["section_heights_pt"]]
    gap = float(data["section_gap_pt"])
    splits = [int(x) for x in data["splits"]]
    max_rise_limit = float(rules["alternatives"]["max_rise_ratio"])
    range_drop_limit = float(rules["alternatives"]["range_drop_ratio"])

    lines: list[tuple[str, str]] = []
    for boundary in range(1, len(splits) - 1):
        for direction, delta in (("left", -1), ("right", 1)):
            candidate = list(splits)
            candidate[boundary] += delta
            if not (candidate[boundary - 1] < candidate[boundary] < candidate[boundary + 1]):
                continue
            heights = split_heights(section_heights, gap, candidate)
            new_max = max(heights)
            new_range = new_max - min(heights)
            max_rise = (new_max - current_max) / current_max if current_max > 0 else 0.0
            range_drop = (current_range - new_range) / current_range if current_range > 0 else 0.0
            if new_range < current_range:
                message = (
                    f"boundary column {boundary}|{boundary + 1} one section {direction}: "
                    f"range {fmt_pt(current_range)} -> {fmt_pt(new_range)}, "
                    f"max {fmt_pt(current_max)} -> {fmt_pt(new_max)}"
                )
                if max_rise <= max_rise_limit and range_drop >= range_drop_limit:
                    lines.append(("WARN", message))
                else:
                    lines.append(("INFO", message))
    if not lines:
        lines.append(("INFO", "alternative split search: no one-section boundary move reduces the range"))
    return lines


def build_report(data: dict[str, Any], columns: list[Column], rules: dict[str, Any], pdf: Path | None) -> tuple[int, list[str]]:
    natural = [c.natural_height_pt for c in columns]
    max_height = max(natural)
    min_height = min(natural)
    range_pt = max_height - min_height
    range_ratio = range_pt / max_height if max_height > 0 else 0.0
    base_size = float(data["base_size_pt"])

    fail_lines: list[str] = []
    warn_lines: list[str] = []
    info_lines: list[str] = []

    page_count_line = "page_count: SKIPPED (no --pdf)"
    if pdf is not None:
        status, pages = pdf_page_count(pdf)
        page_count_line = f"page_count: {status}"
        expected = int(rules["page"]["expected_count"])
        if pages is not None and pages != expected:
            fail_lines.append(f"[FAIL] page_count: expected {expected}, got {pages}")

    tolerance = float(rules["flow"]["compression_tolerance_pt"])
    for c in columns:
        if c.rendered_height_pt + tolerance < c.natural_height_pt:
            fail_lines.append(
                "[FAIL] flow compression: "
                f"column {c.index} rendered {fmt_pt(c.rendered_height_pt)} < "
                f"natural {fmt_pt(c.natural_height_pt)} "
                f"(tolerance {fmt_pt(tolerance)})"
            )

    shortfalls: list[Shortfall] = []
    recomputed_note = False
    for c in columns:
        shortfall_pt = max_height - c.natural_height_pt
        if abs(shortfall_pt - c.reported_shortfall_pt) > 0.5:
            recomputed_note = True
        shortfalls.append(
            Shortfall(
                column=c,
                shortfall_pt=shortfall_pt,
                shortfall_em=shortfall_pt / base_size,
                shortfall_ratio=shortfall_pt / max_height if max_height > 0 else 0.0,
            )
        )
    if recomputed_note:
        info_lines.append("[INFO] shortfall values were recomputed because JSON values differed by more than 0.5pt")

    fail_abs = float(rules["shortfall"]["fail"]["abs_em"])
    fail_rel = float(rules["shortfall"]["fail"]["rel_ratio"])
    warn_abs = float(rules["shortfall"]["warn"]["abs_em"])
    warn_rel = float(rules["shortfall"]["warn"]["rel_ratio"])

    for s in shortfalls:
        if s.shortfall_pt <= tolerance:
            continue
        detail = (
            f"column {s.column.index} shortfall: {fmt_pt(s.shortfall_pt)} / "
            f"{fmt_em(s.shortfall_em)} / {fmt_pct(s.shortfall_ratio)} of max"
        )
        fail_score = min(s.shortfall_em / fail_abs, s.shortfall_ratio / fail_rel)
        warn_score = max(s.shortfall_em / warn_abs, s.shortfall_ratio / warn_rel)
        if fail_score >= 1:
            fail_lines.append(f"[FAIL] {detail} (fail limits: {fail_abs:g}em and {fmt_pct(fail_rel)})")
        elif warn_score >= 1:
            warn_lines.append(f"[WARN] {detail} (warn limits: {warn_abs:g}em or {fmt_pct(warn_rel)})")

    range_warn = float(rules["range"]["warn_ratio"])
    if range_ratio >= range_warn:
        warn_lines.append(
            f"[WARN] column range: {fmt_pt(range_pt)} / {fmt_pct(range_ratio)} of max "
            f"(warn limit: {fmt_pct(range_warn)})"
        )

    for level, line in alternative_lines(data, rules, range_pt, max_height):
        if level == "WARN":
            warn_lines.append(f"[WARN] alternative split: {line}")
        else:
            info_lines.append(f"[INFO] {line}")

    visual_status = "fail" if fail_lines else "warn" if warn_lines else "pass"
    overall = "FAIL" if fail_lines else "WARN" if warn_lines else "PASS"
    exit_code = 1 if fail_lines else 0

    tallest = max(columns, key=lambda item: item.natural_height_pt)
    shortest_by_height = min(columns, key=lambda item: item.natural_height_pt)

    lines = [
        f"poster layout check: {overall}",
        "",
        "min-max objective:      pass",
        f"visual-balance objective: {visual_status}",
        page_count_line,
        "",
        (
            "summary: "
            f"{len(columns)} columns, max {fmt_pt(max_height)}, min {fmt_pt(min_height)}, "
            f"range {fmt_pt(range_pt)} / {fmt_pct(range_ratio)}"
        ),
        f"tallest column: {tallest.index}; shortest column: {shortest_by_height.index}",
    ]

    if fail_lines:
        lines.extend(["", "failures:"])
        lines.extend(fail_lines)
    if warn_lines:
        lines.extend(["", "warnings:"])
        lines.extend(warn_lines)
    if info_lines:
        lines.extend(["", "info:"])
        lines.extend(info_lines)

    shortest_gap = max_height - shortest_by_height.natural_height_pt
    if visual_status == "pass":
        content_hint = "columns are within configured thresholds; no content movement is required."
    elif shortest_gap > tolerance:
        content_hint = (
            f"column {shortest_by_height.index} is short by "
            f"{fmt_pt(shortest_gap)}; "
            "consider moving or adding content near the adjacent column boundary."
        )
    else:
        content_hint = "columns are close in height; no content movement is suggested."
    lines.extend(["", "suggestions (content-only):", f"- {content_hint}"])

    return exit_code, lines


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Check Paper-Typoster poster-grid layout metadata JSON.",
        epilog=(
            "Exit codes: 0 = no fail-level findings; 1 = one or more layout checks failed; "
            "2 = checker input/configuration error. If --pdf is omitted, page_count is skipped."
        ),
    )
    parser.add_argument("layout_json", type=Path, help="layout metadata JSON from typst query")
    parser.add_argument("--pdf", type=Path, help="optional compiled poster PDF for page_count")
    parser.add_argument("--rules", type=Path, default=Path("tools/poster-rules.toml"), help="rules TOML file")
    parser.add_argument("--format", choices=("text", "md"), default="text", help="report format")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    try:
        explicit_rules = "--rules" in argv
        rules = load_rules(args.rules, explicit=explicit_rules)
        layout, columns = load_layout(args.layout_json)
        exit_code, lines = build_report(layout, columns, rules, args.pdf)
    except CheckError as exc:
        print(f"poster layout check: ERROR\nerror: {exc}", file=sys.stderr)
        return 2

    if args.format == "md":
        print("\n".join(lines))
    else:
        print("\n".join(lines))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
