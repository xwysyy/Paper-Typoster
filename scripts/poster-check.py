#!/usr/bin/env python3
"""Check v2 poster telemetry from Typst using only the Python standard library."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import tomllib
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SCHEMAS = {f"paper-typoster-{kind}/v2": kind for kind in ("page", "title", "layout", "section", "card-overflow")}
REPORT_SCHEMA = "paper-typoster-check/v2"
# The exporter uses this threshold to choose its fit.state. Checker rules
# separately decide how large a height difference merits a finding.
FIT_EPSILON_PT = 0.01

DEFAULT_RULES = {
    "shortfall": {
        "fail": {"abs_em": 12.0, "rel_ratio": 0.22},
        "warn": {"abs_em": 8.0, "rel_ratio": 0.15},
    },
    "range": {"warn_ratio": 0.15},
    "flow": {"compression_tolerance_pt": 0.5},
    "page": {"expected_count": 1},
    "alternatives": {"max_rise_ratio": 0.08, "range_drop_ratio": 0.25},
    "title": {"max_height_ratio": 0.28},
    "fill": {"warn_below_ratio": 0.65},
}

ERROR = ("error", "error")
ESCALATE = ("warning", "error")
WARNING = ("warning", "warning")
# Each entry is the action slug and its (human, agent) severities.
DIAGNOSTICS = {
    "page_count_mismatch": ("trim_or_merge_sections", ERROR),
    "page_overflow": ("trim_or_merge_sections", ERROR),
    "flow_compression": ("report_bug", ERROR),
    "section_overflow_x": ("trim_or_wrap_wide_content", ERROR),
    "card_overflow_x": ("trim_or_wrap_wide_content", ERROR),
    "title_overflow": ("shorten_title_or_resize_logos", ERROR),
    "empty_section": ("add_content", ERROR),
    "invalid_fit_state": ("report_bug", ERROR),
    "telemetry_missing": ("use_poster_grid", ERROR),
    "render_telemetry_mismatch": ("report_bug", ERROR),
    "column_imbalance": ("rebalance_columns", ESCALATE),
    "edge_ink": ("trim_or_wrap_wide_content", ESCALATE),
    "gutter_ink": ("trim_or_wrap_wide_content", ESCALATE),
    "hollow_section": ("add_content", ESCALATE),
    "style_override_used": ("restore_preset_style", ESCALATE),
    "page_count_unknown": ("pass_page_count", ESCALATE),
    "column_shortfall_warn": ("rebalance_columns", WARNING),
    "column_range_warn": ("rebalance_columns", WARNING),
    "low_fill_ratio": ("add_content_or_enlarge_figures", WARNING),
    "alternative_split_available": ("rebalance_columns", WARNING),
}


class TelemetryError(ValueError):
    """The telemetry or checker configuration cannot be interpreted safely."""


def _mapping(value: Any, field: str) -> dict:
    if not isinstance(value, dict):
        raise TelemetryError(f"{field} must be an object")
    return value


def _array(value: Any, field: str, count: int) -> list:
    if not isinstance(value, list) or len(value) != count:
        raise TelemetryError(f"{field} must be an array of {count} entries")
    return value


def _required(record: dict, key: str, where: str) -> Any:
    if key not in record:
        raise TelemetryError(f"{where}.{key} is required")
    return record[key]


def _number(value: Any, field: str, *, minimum: float | None = 0, positive: bool = False) -> float:
    if type(value) not in (int, float):
        raise TelemetryError(f"{field} must be a finite number")
    try:
        number = float(value)
    except OverflowError as exc:
        raise TelemetryError(f"{field} must be a finite number") from exc
    if not math.isfinite(number):
        raise TelemetryError(f"{field} must be a finite number")
    if positive and number <= 0:
        raise TelemetryError(f"{field} must be positive")
    if minimum is not None and number < minimum:
        raise TelemetryError(f"{field} must be at least {minimum:g}")
    return number


def _integer(value: Any, field: str, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise TelemetryError(f"{field} must be an integer of at least {minimum}")
    return value


def _string(value: Any, field: str) -> None:
    if not isinstance(value, str):
        raise TelemetryError(f"{field} must be a string")


def _enum(value: Any, field: str, options: tuple[str, ...]) -> None:
    if value not in options:
        raise TelemetryError(f"{field} must be one of {', '.join(options)}")


def _bools(record: dict, where: str, *keys: str) -> None:
    for key in keys:
        if not isinstance(_required(record, key, where), bool):
            raise TelemetryError(f"{where}.{key} must be a boolean")


def _sizes(record: dict, where: str, *keys: str, positive: bool = False) -> None:
    for key in keys:
        _number(_required(record, key, where), f"{where}.{key}", positive=positive)


def _position(record: dict, where: str, *keys: str) -> None:
    for key in keys:
        _number(_required(record, key, where), f"{where}.{key}", minimum=None)


def _check_page(record: dict, where: str) -> None:
    _sizes(record, where, "page_width_pt", "page_height_pt", "base_size_pt", "default_base_size_pt", positive=True)
    margins = _mapping(_required(record, "margin_pt", where), f"{where}.margin_pt")
    _sizes(margins, f"{where}.margin_pt", "left", "right", "top", "bottom")
    _bools(record, where, "style_overridden", "has_footer")
    _string(_required(record, "theme_name", where), f"{where}.theme_name")
    _enum(_required(record, "style", where), f"{where}.style", ("clean", "classic"))
    _enum(_required(record, "title_style", where), f"{where}.title_style", ("plain", "tinted"))
    _enum(_required(record, "header_style", where), f"{where}.header_style", ("bar", "open"))
    for key in ("page_fill_hex", "skyll_hex"):
        value = _required(record, key, where)
        if value is not None and (
            not isinstance(value, str) or re.fullmatch(r"#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?", value) is None
        ):
            raise TelemetryError(f"{where}.{key} must be hex RGB/RGBA or null")


def _check_title(record: dict, where: str) -> None:
    _position(record, where, "x_pt", "y_pt")
    _sizes(record, where, "width_pt", "height_pt", "height_ratio")
    _sizes(record, where, "page_height_pt", positive=True)
    _bools(record, where, "overflow_x")
    _enum(_required(record, "title_style", where), f"{where}.title_style", ("plain", "tinted"))
    bottom = _required(record, "tint_bottom_pt", where)
    if record["title_style"] == "tinted":
        _number(bottom, f"{where}.tint_bottom_pt", positive=True)
        if not record["y_pt"] <= bottom <= record["y_pt"] + record["height_pt"]:
            raise TelemetryError(f"{where}.tint_bottom_pt must lie within the title band")
    elif bottom is not None:
        raise TelemetryError(f"{where}.tint_bottom_pt must be null for a plain title")


def _check_section(record: dict, where: str) -> None:
    _position(record, where, "x_pt", "y_pt", "body_y_pt")
    _sizes(record, where, "width_pt", "height_pt", "body_height_pt")
    _bools(record, where, "overflow_x", "empty")
    _string(_required(record, "title", where), f"{where}.title")
    _enum(_required(record, "header_style", where), f"{where}.header_style", ("bar", "open"))
    column = _required(record, "column", where)
    if column is not None:
        _integer(column, f"{where}.column", 1)


def _check_card_overflow(record: dict, where: str) -> None:
    _position(record, where, "x_pt", "y_pt")
    _string(_required(record, "component", where), f"{where}.component")
    _integer(_required(record, "card_index", where), f"{where}.card_index", 1)


def _valid_splits(splits: list[int], column_count: int, section_count: int) -> bool:
    if splits[0] != 0 or splits[-1] != section_count:
        return False
    if section_count < column_count:
        return splits == [min(index, section_count) for index in range(column_count + 1)]
    return all(start < end for start, end in zip(splits, splits[1:]))


def _check_layout(record: dict, where: str) -> None:
    column_count = _integer(_required(record, "column_count", where), f"{where}.column_count", 1)
    section_count = _integer(_required(record, "section_count", where), f"{where}.section_count")
    _string(_required(record, "id", where), f"{where}.id")
    _enum(_required(record, "balance", where), f"{where}.balance", ("min-max", "min-range"))
    _sizes(record, where, "base_size_pt", positive=True)
    _sizes(record, where, "gutter_pt", "section_gap_pt", "layout_container_height_pt", "available_height_pt")
    origin = _mapping(_required(record, "grid_origin_pt", where), f"{where}.grid_origin_pt")
    _position(origin, f"{where}.grid_origin_pt", "x", "y")

    for band in ("top", "bottom"):
        height_key = f"{band}_band_height_pt"
        position_key = f"{band}_band_y_pt"
        page_key = f"{band}_band_page"
        _sizes(record, where, height_key)
        band_y = _required(record, position_key, where)
        band_page = _required(record, page_key, where)
        if band_page is None:
            if band_y is not None or record[height_key] != 0:
                raise TelemetryError(f"{where}.{page_key} is needed for a band with geometry")
        else:
            _integer(band_page, f"{where}.{page_key}", 1)
            _number(band_y, f"{where}.{position_key}", minimum=None)

    splits = _array(_required(record, "splits", where), f"{where}.splits", column_count + 1)
    for index, index_value in enumerate(splits):
        _integer(index_value, f"{where}.splits[{index}]")
    if not _valid_splits(splits, column_count, section_count):
        raise TelemetryError(f"{where}.splits must partition the sections into ordered columns")

    widths = _array(_required(record, "col_widths_pt", where), f"{where}.col_widths_pt", column_count)
    heights = _array(_required(record, "section_heights_pt", where), f"{where}.section_heights_pt", section_count)
    matrix_key = "section_heights_by_column_pt"
    matrix = _array(_required(record, matrix_key, where), f"{where}.{matrix_key}", column_count)
    columns = _array(_required(record, "columns", where), f"{where}.columns", column_count)
    for index, height in enumerate(heights):
        _number(height, f"{where}.section_heights_pt[{index}]")

    for index, raw_col in enumerate(columns):
        col_where = f"{where}.columns[{index}]"
        col = _mapping(raw_col, col_where)
        _number(widths[index], f"{where}.col_widths_pt[{index}]", positive=True)
        _position(col, col_where, "x_pt", "y_pt")
        _sizes(col, col_where, "width_pt", positive=True)
        _sizes(col, col_where, "natural_height_pt", "rendered_height_pt", "shortfall_vs_max_pt", "fill_ratio", "overflow_pt")
        start, end = splits[index:index + 2]
        expected = {"index": index + 1, "start": start, "end": end, "section_count": end - start}
        for key, expected_value in expected.items():
            if _integer(_required(col, key, col_where), f"{col_where}.{key}") != expected_value:
                raise TelemetryError(f"{col_where}.{key} conflicts with splits")

        row_field = f"{where}.{matrix_key}[{index}]"
        row = _array(matrix[index], row_field, section_count)
        for section, height in enumerate(row):
            _number(height, f"{row_field}[{section}]")
        if any(abs(a - b) > FIT_EPSILON_PT for a, b in zip(row[start:end], heights[start:end])):
            raise TelemetryError(f"{row_field} conflicts with assigned section heights")

    fit_where = f"{where}.fit"
    fit = _mapping(_required(record, "fit", where), fit_where)
    _enum(_required(fit, "state", fit_where), f"{fit_where}.state", ("normal", "overflow", "compressed"))
    _sizes(fit, fit_where, "max_fill_ratio", "min_fill_ratio", "range_ratio", "page_overflow_ratio")


RECORD_CHECKS = {
    "page": _check_page,
    "title": _check_title,
    "layout": _check_layout,
    "section": _check_section,
    "card-overflow": _check_card_overflow,
}


def parse_telemetry(raw: Any) -> dict[str, list[dict]]:
    """Validate one metadata-value array and bucket its records by kind."""
    if not isinstance(raw, list):
        raise TelemetryError("telemetry must be a JSON array of metadata values")
    records: dict[str, list[dict]] = {kind: [] for kind in RECORD_CHECKS}
    for index, value in enumerate(raw):
        where = f"record[{index}]"
        record = _mapping(value, where)
        schema = _required(record, "schema", where)
        if not isinstance(schema, str) or schema not in SCHEMAS:
            raise TelemetryError(f"{where}.schema is unsupported: {schema!r}")
        kind = SCHEMAS[schema]
        where = f"{where} ({kind})"
        _integer(_required(record, "page", where), f"{where}.page", 1)
        RECORD_CHECKS[kind](record, where)
        records[kind].append(record)
    return records


def _merge_rules(defaults: dict, override: dict, where: str) -> dict:
    merged = {}
    unknown = sorted(override.keys() - defaults.keys())
    if unknown:
        raise TelemetryError(f"unknown rule {where}.{unknown[0]}")
    for key, default in defaults.items():
        field = f"{where}.{key}"
        value = override.get(key, default)
        if isinstance(default, dict):
            merged[key] = _merge_rules(default, _mapping(override.get(key, {}), field), field)
        elif isinstance(default, int):
            merged[key] = _integer(value, field, 1)
        else:
            merged[key] = _number(value, field)
            if key.endswith("_ratio") and merged[key] > 1:
                raise TelemetryError(f"{field} must be at most 1")
    return merged


def load_rules(path: Path | str | None = None) -> dict:
    overrides = {}
    if path is not None:
        try:
            with Path(path).open("rb") as handle:
                overrides = tomllib.load(handle)
        except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
            raise TelemetryError(f"cannot read rules {path}: {exc}") from exc
    return _merge_rules(DEFAULT_RULES, overrides, "rules")


def add_diagnostic(
    report: dict,
    code: str,
    message: str,
    *,
    page: int | None = None,
    details: dict | None = None,
) -> None:
    action, severities = DIAGNOSTICS[code]
    diagnostic = {
        "type": code,
        "severity": severities[report["profile"] == "agent"],
        "message": message,
        "action": action,
    }
    if page is not None:
        diagnostic["page"] = page
    if details is not None:
        diagnostic["details"] = details
    report["diagnostics"].append(diagnostic)


def _check_fit(report: dict, layout: dict, manifest: dict | None, tolerance: float) -> None:
    fit = layout["fit"]
    page = layout["page"]
    rendered = [col["rendered_height_pt"] for col in layout["columns"]]
    max_rendered = max(rendered)
    available = layout["available_height_pt"]
    for col in layout["columns"]:
        delta = col["natural_height_pt"] - col["rendered_height_pt"]
        if delta > tolerance:
            add_diagnostic(
                report, "flow_compression", f"Column {col['index']} renders {delta:.2f} pt shorter than measured.",
                page=page, details={"column": col["index"], "compression_pt": delta},
            )

    band_space = layout["top_band_height_pt"] + layout["bottom_band_height_pt"]
    band_space += layout["section_gap_pt"] * sum(layout[f"{band}_band_page"] is not None for band in ("top", "bottom"))
    column_budget = layout["layout_container_height_pt"] - band_space
    overflow = max(0, band_space + max_rendered - layout["layout_container_height_pt"])
    if fit["state"] == "overflow" or max_rendered > available + tolerance or overflow > tolerance:
        add_diagnostic(
            report, "page_overflow", f"Layout {layout['id']!r} exceeds its {available:.2f} pt column budget.",
            page=page, details={"available_height_pt": available, "max_rendered_height_pt": max_rendered,
                                "page_overflow_ratio": fit["page_overflow_ratio"]},
        )

    compressed = any(
        col["rendered_height_pt"] + FIT_EPSILON_PT < col["natural_height_pt"] for col in layout["columns"]
    )
    expected = "overflow" if overflow > FIT_EPSILON_PT else "compressed" if compressed else "normal"
    problems = []
    if abs(available - max(0, column_budget)) > FIT_EPSILON_PT:
        problems.append("available height disagrees with the container and bands")
    if fit["state"] != expected:
        problems.append(f"expected state {expected!r} from measured heights")
    if abs(fit["max_fill_ratio"] - fit["min_fill_ratio"] - fit["range_ratio"]) > 1e-6:
        problems.append("range ratio disagrees with the maximum and minimum")
    if overflow > FIT_EPSILON_PT and fit["page_overflow_ratio"] == 0:
        problems.append("positive overflow height requires a positive overflow ratio")
    if overflow == 0 and fit["page_overflow_ratio"] > 1e-6:
        problems.append("overflow ratio is positive despite no measured overflow")
    if any(abs(col["overflow_pt"] - max(0, col["rendered_height_pt"] - available)) > FIT_EPSILON_PT
           for col in layout["columns"]):
        problems.append("column overflow disagrees with the rendered heights")
    if manifest is not None:
        page_height = manifest["page_height_pt"]
        denominator = available or page_height
        if (
            abs(fit["max_fill_ratio"] - max_rendered / denominator) > 1e-6
            or abs(fit["min_fill_ratio"] - min(rendered) / denominator) > 1e-6
        ):
            problems.append("fill ratios disagree with the rendered column heights")
        if abs(fit["page_overflow_ratio"] - overflow / page_height) > 1e-6:
            problems.append("overflow ratio disagrees with the page-height overrun")
    if problems:
        add_diagnostic(report, "invalid_fit_state", f"Layout {layout['id']!r}: " + ", ".join(problems) + ".", page=page)


def _check_balance(report: dict, layout: dict, rules: dict) -> None:
    page = layout["page"]
    natural = [col["natural_height_pt"] for col in layout["columns"]]
    max_height = max(natural)
    max_fill = layout["fit"]["max_fill_ratio"]
    range_ratio = layout["fit"]["range_ratio"]
    for col, height in zip(layout["columns"], natural):
        shortfall = max_height - height
        if shortfall <= 0:
            continue
        em = shortfall / layout["base_size_pt"]
        ratio = shortfall / max_height
        fail = rules["shortfall"]["fail"]
        warn = rules["shortfall"]["warn"]
        if em >= fail["abs_em"] and ratio >= fail["rel_ratio"]:
            code = "column_imbalance"
        elif em >= warn["abs_em"] or ratio >= warn["rel_ratio"]:
            code = "column_shortfall_warn"
        else:
            continue
        add_diagnostic(
            report, code, f"Column {col['index']} is {shortfall:.2f} pt ({em:.1f} em, {ratio:.1%}) shorter than the tallest.",
            page=page, details={"column": col["index"], "shortfall_pt": shortfall, "shortfall_em": em,
                                "shortfall_ratio": ratio},
        )

    if range_ratio >= rules["range"]["warn_ratio"]:
        add_diagnostic(
            report, "column_range_warn", f"The column fill range is {range_ratio:.1%} of available height.",
            page=page, details={"range_ratio": range_ratio},
        )
    if max_fill < rules["fill"]["warn_below_ratio"]:
        add_diagnostic(
            report, "low_fill_ratio", f"The tallest column fills {max_fill:.1%} of available height.",
            page=page, details={"max_fill_ratio": max_fill},
        )

    current_range = max_height - min(natural)
    if current_range <= 0:
        return
    limits = rules["alternatives"]
    splits = layout["splits"]
    gap = layout["section_gap_pt"]
    matrix = layout["section_heights_by_column_pt"]
    alternatives = []
    for boundary in range(1, len(splits) - 1):
        for delta in (-1, 1):
            candidate = splits.copy()
            candidate[boundary] += delta
            if not _valid_splits(candidate, len(natural), layout["section_count"]):
                continue
            heights = [
                sum(row[start:end]) + gap * max(0, end - start - 1)
                for row, start, end in zip(matrix, candidate, candidate[1:])
            ]
            new_max = max(heights)
            new_range = new_max - min(heights)
            if (
                new_max <= layout["available_height_pt"]
                and new_max <= max_height * (1 + limits["max_rise_ratio"])
                and new_range < current_range
                and new_range <= current_range * (1 - limits["range_drop_ratio"])
            ):
                alternatives.append((new_range, new_max, candidate, heights))
    if alternatives:
        new_range, new_max, candidate, heights = min(alternatives)
        drop = (current_range - new_range) / current_range
        add_diagnostic(
            report, "alternative_split_available",
            f"Move one section boundary to use {candidate}; it reduces the height range by {drop:.1%}.",
            page=page, details={"splits": candidate, "column_heights_pt": heights, "range_drop_ratio": drop,
                                "max_rise_ratio": (new_max - max_height) / max_height},
        )


def _check_section_coverage(report: dict, layouts: list[dict], sections: list[dict]) -> None:
    columns = defaultdict(list)
    for layout_index, layout in enumerate(layouts):
        for column in layout["columns"]:
            columns[layout["page"], column["index"]].append((layout_index, column))

    counts = Counter()
    for section in sections:
        index = section["column"]
        if index is None:
            continue
        x, y = section["x_pt"], section["y_pt"]
        right = x + section["width_pt"]
        matches = [
            (layout_index, column) for layout_index, column in columns[section["page"], index]
            if column["x_pt"] - FIT_EPSILON_PT <= x
            and right <= column["x_pt"] + column["width_pt"] + FIT_EPSILON_PT
            and column["y_pt"] - FIT_EPSILON_PT <= y < column["y_pt"] + column["rendered_height_pt"]
        ]
        if matches:
            # IDs may repeat. Match the physical column, preferring the nearest
            # grid start when a section contains a nested grid at the same width.
            layout_index, _ = max(matches, key=lambda match: match[1]["y_pt"])
            counts[layout_index, index] += 1
        else:
            add_diagnostic(
                report, "telemetry_missing", f"Section {section['title']!r} has no matching grid column.",
                page=section["page"], details={"title": section["title"], "column": index},
            )

    for layout_index, layout in enumerate(layouts):
        actual = [counts[layout_index, column["index"]] for column in layout["columns"]]
        expected = [column["section_count"] for column in layout["columns"]]
        if actual != expected:
            add_diagnostic(
                report, "telemetry_missing",
                f"Layout {layout['id']!r} declares {layout['section_count']} sections; "
                f"found {sum(actual)} section records (columns {actual}, expected {expected}).",
                page=layout["page"], details={"layout_id": layout["id"], "grid_origin_pt": layout["grid_origin_pt"],
                                              "expected_by_column": expected, "actual_by_column": actual},
            )


def check_geometry(
    records: dict[str, list[dict]],
    rules: dict,
    *,
    profile: str = "human",
    page_count: int | None = None,
) -> dict:
    expected_count = rules["page"]["expected_count"]
    report = {
        "schema": REPORT_SCHEMA,
        "profile": profile,
        "summary": {
            "page_count": page_count,
            "expected_page_count": expected_count,
            "layouts": len(records["layout"]),
        },
        "diagnostics": [],
    }
    if page_count is None:
        add_diagnostic(report, "page_count_unknown", "The physical page count was not supplied.")
    else:
        _integer(page_count, "page_count", 1)
        if page_count != expected_count:
            add_diagnostic(
                report, "page_count_mismatch", f"Expected {expected_count} physical page(s), found {page_count}.",
                details={"expected": expected_count, "actual": page_count},
            )

    pages = {record["page"]: record for record in records["page"]}
    layout_pages = {record["page"] for record in records["layout"]}
    for kind in ("page", "layout"):
        if not records[kind]:
            add_diagnostic(report, "telemetry_missing", f"No v2 {kind} telemetry was found.")
    for page in sorted(set(pages) - layout_pages):
        if layout_pages:
            add_diagnostic(report, "telemetry_missing", "The page has no layout telemetry.", page=page)
    for page in sorted(layout_pages - set(pages)):
        if pages:
            add_diagnostic(report, "telemetry_missing", "The layout page has no page telemetry.", page=page)
    if page_count is not None:
        covered = set(pages) | layout_pages
        unreported = page_count - sum(page <= page_count for page in covered)
        if unreported > 0 and covered:
            add_diagnostic(report, "telemetry_missing", f"{unreported} rendered page(s) have no telemetry.")
    for record in records["page"]:
        if record["style_overridden"]:
            add_diagnostic(
                report, "style_override_used", "The poster uses a smaller font or margin than its preset.",
                page=record["page"],
            )
    for title in records["title"]:
        if title["overflow_x"] or title["height_ratio"] > rules["title"]["max_height_ratio"]:
            add_diagnostic(
                report, "title_overflow", f"The title extends horizontally or occupies too much of the page ({title['height_ratio']:.1%}).",
                page=title["page"], details={"height_ratio": title["height_ratio"], "overflow_x": title["overflow_x"]},
            )
    for section in records["section"]:
        page = section["page"]
        name = section["title"]
        if section["overflow_x"]:
            add_diagnostic(report, "section_overflow_x", f"Section {name!r} exceeds its width.", page=page, details={"title": name})
        if section["empty"] or section["body_height_pt"] <= FIT_EPSILON_PT:
            add_diagnostic(
                report, "empty_section", f"Section {name!r} has no measurable content.",
                page=page, details={"title": name, "body_height_pt": section["body_height_pt"]},
            )
    for card in records["card-overflow"]:
        component = card["component"]
        index = card["card_index"]
        add_diagnostic(
            report, "card_overflow_x",
            f"Card {index} in {component} exceeds its content width at ({card['x_pt']:.1f}, {card['y_pt']:.1f}) pt.",
            page=card["page"],
            details={key: card[key] for key in ("component", "card_index", "x_pt", "y_pt")},
        )
    _check_section_coverage(report, records["layout"], records["section"])
    for layout in records["layout"]:
        _check_fit(report, layout, pages.get(layout["page"]), rules["flow"]["compression_tolerance_pt"])
        _check_balance(report, layout, rules)
    return report


def add_report_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--rules", type=Path, help="TOML overrides for the default checker thresholds")
    parser.add_argument("--profile", choices=("human", "agent"), default="human")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--strict", action="store_true", help="fail on warnings as well as errors")
    parser.add_argument("--advisory", action="store_true", help="report diagnostics without returning exit 1")


def finish(report: dict, args: argparse.Namespace) -> int:
    findings = report["diagnostics"]
    errors = sum(finding["severity"] == "error" for finding in findings)
    warnings = len(findings) - errors
    failed = bool(errors or (args.strict and warnings))
    status = "fail" if failed else "warn" if warnings else "pass"
    report["summary"].update(status=status, errors=errors, warnings=warnings)
    if args.format == "json":
        print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    else:
        count = report["summary"]["page_count"]
        page_count = str(count) if count is not None else "unknown"
        print(f"Paper-Typoster check: {status.upper()} ({report['profile']})")
        print(f"Pages: {page_count} / expected {report['summary']['expected_page_count']}")
        for finding in findings:
            page = f" on page {finding['page']}" if "page" in finding else ""
            print(f"[{finding['severity'].upper()}] {finding['type']}{page}: {finding['message']} ({finding['action']})")
    return int(failed and not args.advisory)


def report_error(message: str, format: str = "text") -> int:
    if format == "json":
        print(json.dumps({"schema": REPORT_SCHEMA, "error": message}, ensure_ascii=False))
    else:
        print(f"Paper-Typoster check: ERROR\n{message}", file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("telemetry", type=Path, help="JSON metadata values from typst eval; use - for stdin")
    parser.add_argument("--page-count", type=int, help="physical page count from the rendered output")
    add_report_arguments(parser)
    args = parser.parse_args(argv)
    try:
        if str(args.telemetry) == "-":
            raw = json.load(sys.stdin)
        else:
            with args.telemetry.open(encoding="utf-8") as handle:
                raw = json.load(handle)
        records = parse_telemetry(raw)
        report = check_geometry(records, load_rules(args.rules), profile=args.profile, page_count=args.page_count)
    except (OSError, UnicodeError, json.JSONDecodeError, TelemetryError) as exc:
        return report_error(str(exc), args.format)
    return finish(report, args)


if __name__ == "__main__":
    raise SystemExit(main())
