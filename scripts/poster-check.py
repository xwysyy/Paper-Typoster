#!/usr/bin/env python3
"""Check v2 poster telemetry from Typst using only the Python standard library."""

import argparse
import json
import math
import re
import sys
import tomllib
from collections import Counter, defaultdict
from functools import partial
from itertools import product
from pathlib import Path

REPORT_SCHEMA = "paper-typoster-check/v2"
FIT_EPSILON_PT = 0.01

DEFAULT_RULES = {
    "shortfall": {"fail": {"abs_em": 12.0, "rel_ratio": 0.22}, "warn": {"abs_em": 8.0, "rel_ratio": 0.15}},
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
DIAGNOSTICS = {
    code: (action, levels)
    for levels, action, codes in [
        (ERROR, "trim_or_merge_sections", "page_count_mismatch page_overflow"),
        (ERROR, "report_bug", "flow_compression invalid_fit_state render_telemetry_mismatch"),
        (ERROR, "trim_or_wrap_wide_content", "section_overflow_x card_overflow_x"),
        (ERROR, "shorten_title_or_resize_logos", "title_overflow"),
        (ERROR, "add_content", "empty_section"),
        (ERROR, "use_poster_grid", "telemetry_missing"),
        (ESCALATE, "rebalance_columns", "column_imbalance"),
        (ESCALATE, "trim_or_wrap_wide_content", "edge_ink gutter_ink"),
        (ESCALATE, "add_content", "hollow_section"),
        (ESCALATE, "restore_preset_style", "style_override_used"),
        (ESCALATE, "pass_page_count", "page_count_unknown"),
        (WARNING, "rebalance_columns", "column_shortfall_warn column_range_warn alternative_split_available"),
        (WARNING, "add_content_or_enlarge_figures", "low_fill_ratio"),
    ] for code in codes.split()
}


class TelemetryError(ValueError):
    """The telemetry or checker configuration cannot be interpreted safely."""


def _finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


# Scalars, enum tuples and nested dictionaries describe the required v2 fields.
# None defers a field's value check until its sibling fields have been read.
SCALARS = {
    "coordinate": (_finite, "a finite number"),
    "size": (lambda v: _finite(v) and v >= 0, "at least 0"),
    "positive": (lambda v: _finite(v) and v > 0, "positive"),
    "count": (lambda v: type(v) is int and v >= 0, "an integer of at least 0"),
    "index": (lambda v: type(v) is int and v >= 1, "an integer of at least 1"),
    "bool": (lambda v: isinstance(v, bool), "a boolean"),
    "text": (lambda v: isinstance(v, str), "a string"),
    "color": (lambda v: v is None or isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?", v),
              "hex RGB/RGBA or null"),
}
POSITION = dict(x_pt="coordinate", y_pt="coordinate")
BOX = dict(POSITION, width_pt="size", height_pt="size", overflow_x="bool")
TITLE_STYLES = ("plain", "tinted")
HEADER_STYLES = ("bar", "open")
FIELDS = {
    "page": dict(page_width_pt="positive", page_height_pt="positive", base_size_pt="positive",
                 default_base_size_pt="positive", margin_pt=dict.fromkeys(("left", "right", "top", "bottom"), "size"),
                 style_overridden="bool", has_footer="bool", theme_name="text", style=("clean", "classic"),
                 title_style=TITLE_STYLES, header_style=HEADER_STYLES, page_fill_hex="color", skyll_hex="color"),
    "title": dict(BOX, height_ratio="size", page_height_pt="positive", title_style=TITLE_STYLES, tint_bottom_pt=None),
    "layout": dict(column_count="index", section_count="count", id="text", balance=("min-max", "min-range"),
                   base_size_pt="positive", gutter_pt="size", section_gap_pt="size",
                   layout_container_height_pt="size", available_height_pt="size",
                   grid_origin_pt=dict(x="coordinate", y="coordinate"),
                   top_band_height_pt="size", top_band_y_pt=None, top_band_page=None,
                   bottom_band_height_pt="size", bottom_band_y_pt=None, bottom_band_page=None,
                   splits=None, col_widths_pt=None, section_heights_pt=None, section_heights_by_column_pt=None,
                   columns=None, fit=dict(state=("normal", "overflow", "compressed"), max_fill_ratio="size",
                                          min_fill_ratio="size", range_ratio="size", page_overflow_ratio="size")),
    "section": dict(BOX, body_y_pt="coordinate", body_height_pt="size", empty="bool", title="text",
                    header_style=HEADER_STYLES, column=None),
    "card-overflow": dict(POSITION, component="text", card_index="index"),
}
SCHEMAS = {f"paper-typoster-{kind}/v2": kind for kind in FIELDS}
COLUMN = dict(POSITION, width_pt="positive", natural_height_pt="size", rendered_height_pt="size",
              shortfall_vs_max_pt="size", fill_ratio="size", overflow_pt="size",
              index="count", start="count", end="count", section_count="count")


def _validate(value, rule, field):
    if isinstance(rule, dict):
        if not isinstance(value, dict):
            raise TelemetryError(f"{field} must be an object")
        for key, child in rule.items():
            if key not in value:
                raise TelemetryError(f"{field}.{key} is required")
            _validate(value[key], child, f"{field}.{key}")
    elif isinstance(rule, tuple):
        if value not in rule:
            raise TelemetryError(f"{field} must be one of {', '.join(rule)}")
    elif rule is not None:
        valid, expected = SCALARS[rule]
        if not valid(value):
            if rule in ("size", "positive") and not _finite(value):
                expected = "a finite number"
            raise TelemetryError(f"{field} must be {expected}")


def _array(values, count, rule, field):
    if not isinstance(values, list) or len(values) != count:
        raise TelemetryError(f"{field} must be an array of {count} entries")
    for i, value in enumerate(values):
        _validate(value, rule, f"{field}[{i}]")


def _valid_splits(splits, columns, sections):
    if sections < columns:
        return splits == [min(i, sections) for i in range(columns + 1)]
    return splits[0] == 0 and splits[-1] == sections and all(a < b for a, b in zip(splits, splits[1:]))


def _check_layout(layout, where):
    for band in ("top_band", "bottom_band"):
        page, y = layout[f"{band}_page"], layout[f"{band}_y_pt"]
        if page is not None:
            _validate(page, "index", f"{where}.{band}_page")
            _validate(y, "coordinate", f"{where}.{band}_y_pt")
        elif y is not None or layout[f"{band}_height_pt"]:
            raise TelemetryError(f"{where}.{band}_page is needed for a band with geometry")
    n, m = layout["column_count"], layout["section_count"]
    splits, heights = layout["splits"], layout["section_heights_pt"]
    _array(splits, n + 1, "count", f"{where}.splits")
    if not _valid_splits(splits, n, m):
        raise TelemetryError(f"{where}.splits must partition the sections into ordered columns")
    _array(layout["col_widths_pt"], n, "positive", f"{where}.col_widths_pt")
    _array(heights, m, "size", f"{where}.section_heights_pt")
    _array(layout["columns"], n, COLUMN, f"{where}.columns")
    matrix = layout["section_heights_by_column_pt"]
    _array(matrix, n, None, f"{where}.section_heights_by_column_pt")
    for i, (column, row) in enumerate(zip(layout["columns"], matrix)):
        start, end = splits[i:i + 2]
        for key, value in dict(index=i + 1, start=start, end=end, section_count=end - start).items():
            if column[key] != value:
                raise TelemetryError(f"{where}.columns[{i}].{key} conflicts with splits")
        path = f"{where}.section_heights_by_column_pt[{i}]"
        _array(row, m, "size", path)
        if any(abs(row[j] - heights[j]) > FIT_EPSILON_PT for j in range(start, end)):
            raise TelemetryError(f"{path} conflicts with assigned section heights")


def parse_telemetry(raw) -> dict[str, list[dict]]:
    if not isinstance(raw, list):
        raise TelemetryError("telemetry must be a JSON array of metadata values")
    records = {kind: [] for kind in SCHEMAS.values()}
    for i, row in enumerate(raw):
        where = f"record[{i}]"
        _validate(row, {"schema": None}, where)
        schema = row["schema"]
        if not isinstance(schema, str) or schema not in SCHEMAS:
            raise TelemetryError(f"{where}.schema is unsupported: {schema!r}")
        kind = SCHEMAS[schema]
        where += f" ({kind})"
        _validate(row, {"page": "index", **FIELDS[kind]}, where)
        if kind == "layout":
            _check_layout(row, where)
        elif kind == "section" and row["column"] is not None:
            _validate(row["column"], "index", f"{where}.column")
        elif kind == "title":
            bottom = row["tint_bottom_pt"]
            if row["title_style"] == "tinted":
                _validate(bottom, "positive", f"{where}.tint_bottom_pt")
                if not row["y_pt"] <= bottom <= row["y_pt"] + row["height_pt"]:
                    raise TelemetryError(f"{where}.tint_bottom_pt must lie within the title band")
            elif bottom is not None:
                raise TelemetryError(f"{where}.tint_bottom_pt must be null for a plain title")
        records[kind].append(row)
    return records


def _merge_rules(defaults, overrides, path="rules"):
    _validate(overrides, {}, path)
    unknown = overrides.keys() - defaults.keys()
    if unknown:
        raise TelemetryError(f"unknown rule {path}.{min(unknown)}")
    result = {}
    for key, default in defaults.items():
        field = f"{path}.{key}"
        if isinstance(default, dict):
            result[key] = _merge_rules(default, overrides.get(key, {}), field)
        else:
            value = overrides.get(key, default)
            _validate(value, "index" if isinstance(default, int) else "size", field)
            if key.endswith("_ratio") and value > 1:
                raise TelemetryError(f"{field} must be at most 1")
            result[key] = type(default)(value)
    return result


def load_rules(path: Path | str | None = None) -> dict:
    try:
        overrides = tomllib.loads(Path(path).read_text("utf-8")) if path is not None else {}
        return _merge_rules(DEFAULT_RULES, overrides)
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        raise TelemetryError(f"cannot read rules {path}: {exc}") from exc


def add_diagnostic(report: dict, code: str, message: str, *, page=None, details=None) -> None:
    action, levels = DIAGNOSTICS[code]
    finding = dict(type=code, severity=levels[report["profile"] == "agent"], message=message, action=action)
    if page is not None:
        finding["page"] = page
    if details is not None:
        finding["details"] = details
    report["diagnostics"].append(finding)


def _check_fit(layout, manifest, tolerance, emit):
    fit, cols = layout["fit"], layout["columns"]
    available, eps = layout["available_height_pt"], FIT_EPSILON_PT
    rendered = [c["rendered_height_pt"] for c in cols]
    high, low = max(rendered), min(rendered)
    for col, height in zip(cols, rendered):
        delta = col["natural_height_pt"] - height
        if delta > tolerance:
            emit("flow_compression", f"Column {col['index']} renders {delta:.2f} pt shorter than measured.",
                 column=col["index"], compression_pt=delta)
    bands = layout["top_band_height_pt"] + layout["bottom_band_height_pt"]
    bands += layout["section_gap_pt"] * sum(layout[f"{b}_band_page"] is not None for b in ("top", "bottom"))
    overflow = max(0, bands + high - layout["layout_container_height_pt"])
    ratio = fit["page_overflow_ratio"]
    if fit["state"] == "overflow" or high > available + tolerance or overflow > tolerance:
        emit("page_overflow", f"Layout {layout['id']!r} exceeds its {available:.2f} pt column budget.",
             available_height_pt=available, max_rendered_height_pt=high, page_overflow_ratio=ratio)
    compressed = any(h + eps < c["natural_height_pt"] for h, c in zip(rendered, cols))
    expected = "overflow" if overflow > eps else "compressed" if compressed else "normal"
    problems = []
    if abs(available - max(0, layout["layout_container_height_pt"] - bands)) > eps:
        problems.append("available height disagrees with the container and bands")
    if fit["state"] != expected:
        problems.append(f"expected state {expected!r} from measured heights")
    if abs(fit["max_fill_ratio"] - fit["min_fill_ratio"] - fit["range_ratio"]) > 1e-6:
        problems.append("range ratio disagrees with the maximum and minimum")
    if overflow > eps and ratio == 0:
        problems.append("positive overflow height requires a positive overflow ratio")
    if overflow == 0 and ratio > 1e-6:
        problems.append("overflow ratio is positive despite no measured overflow")
    if any(abs(c["overflow_pt"] - max(0, h - available)) > eps for c, h in zip(cols, rendered)):
        problems.append("column overflow disagrees with the rendered heights")
    if manifest:
        denominator = available or manifest["page_height_pt"]
        if (abs(fit["max_fill_ratio"] - high / denominator) > 1e-6
                or abs(fit["min_fill_ratio"] - low / denominator) > 1e-6):
            problems.append("fill ratios disagree with the rendered column heights")
        if abs(ratio - overflow / manifest["page_height_pt"]) > 1e-6:
            problems.append("overflow ratio disagrees with the page-height overrun")
    if problems:
        emit("invalid_fit_state", f"Layout {layout['id']!r}: " + ", ".join(problems) + ".")


def _check_balance(layout, rules, emit):
    natural = [c["natural_height_pt"] for c in layout["columns"]]
    tallest = max(natural)
    fail, warn = rules["shortfall"]["fail"], rules["shortfall"]["warn"]
    for i, height in enumerate(natural, 1):
        shortfall = tallest - height
        if shortfall <= 0:
            continue
        em, ratio = shortfall / layout["base_size_pt"], shortfall / tallest
        if em >= fail["abs_em"] and ratio >= fail["rel_ratio"]:
            code = "column_imbalance"
        elif em >= warn["abs_em"] or ratio >= warn["rel_ratio"]:
            code = "column_shortfall_warn"
        else:
            continue
        emit(code, f"Column {i} is {shortfall:.2f} pt ({em:.1f} em, {ratio:.1%}) shorter than the tallest.",
             column=i, shortfall_pt=shortfall, shortfall_em=em, shortfall_ratio=ratio)
    spread, fill = layout["fit"]["range_ratio"], layout["fit"]["max_fill_ratio"]
    if spread >= rules["range"]["warn_ratio"]:
        emit("column_range_warn", f"The column fill range is {spread:.1%} of available height.", range_ratio=spread)
    if fill < rules["fill"]["warn_below_ratio"]:
        emit("low_fill_ratio", f"The tallest column fills {fill:.1%} of available height.", max_fill_ratio=fill)

    current = tallest - min(natural)
    if not current:
        return
    limits, gap = rules["alternatives"], layout["section_gap_pt"]
    ceiling = min(layout["available_height_pt"], tallest * (1 + limits["max_rise_ratio"]))
    alternatives = []
    for i, delta in product(range(1, len(natural)), (-1, 1)):
        splits = layout["splits"].copy()
        splits[i] += delta
        if not _valid_splits(splits, len(natural), layout["section_count"]):
            continue
        heights = [sum(row[a:b]) + gap * max(0, b - a - 1)
                   for row, a, b in zip(layout["section_heights_by_column_pt"], splits, splits[1:])]
        high = max(heights)
        difference = high - min(heights)
        if high <= ceiling and difference < current and difference <= current * (1 - limits["range_drop_ratio"]):
            alternatives.append((difference, high, splits, heights))
    if alternatives:
        difference, high, splits, heights = min(alternatives)
        drop = (current - difference) / current
        emit("alternative_split_available",
             f"Move one section boundary to use {splits}; it reduces the height range by {drop:.1%}.",
             splits=splits, column_heights_pt=heights, range_drop_ratio=drop, max_rise_ratio=(high - tallest) / tallest)


def _check_section_coverage(layouts, sections, emit):
    columns, counts = defaultdict(list), Counter()
    for i, layout in enumerate(layouts):
        for col in layout["columns"]:
            columns[layout["page"], col["index"]].append((i, col))
    for s in sections:
        page, index = s["page"], s["column"]
        if index is None:
            continue
        x, y, eps = s["x_pt"], s["y_pt"], FIT_EPSILON_PT
        matches = [(i, c) for i, c in columns[page, index]
                   if c["x_pt"] - eps <= x and x + s["width_pt"] <= c["x_pt"] + c["width_pt"] + eps
                   and c["y_pt"] - eps <= y < c["y_pt"] + c["rendered_height_pt"]]
        if matches:
            # Nested grids can share IDs and widths. Use the closest physical origin.
            i, _ = max(matches, key=lambda pair: pair[1]["y_pt"])
            counts[i, index] += 1
        else:
            emit("telemetry_missing", f"Section {s['title']!r} has no matching grid column.", page,
                 title=s["title"], column=index)
    for i, layout in enumerate(layouts):
        actual = [counts[i, c["index"]] for c in layout["columns"]]
        expected = [c["section_count"] for c in layout["columns"]]
        if actual != expected:
            emit("telemetry_missing", f"Layout {layout['id']!r} declares {layout['section_count']} sections; "
                 f"found {sum(actual)} section records (columns {actual}, expected {expected}).", layout["page"],
                 layout_id=layout["id"], grid_origin_pt=layout["grid_origin_pt"],
                 expected_by_column=expected, actual_by_column=actual)


def check_geometry(records: dict, rules: dict, *, profile: str = "human", page_count: int | None = None) -> dict:
    expected = rules["page"]["expected_count"]
    layouts = records["layout"]
    summary = dict(page_count=page_count, expected_page_count=expected, layouts=len(layouts))
    report = dict(schema=REPORT_SCHEMA, profile=profile, summary=summary, diagnostics=[])

    def emit(code, message, page=None, **details):
        add_diagnostic(report, code, message, page=page, details=details or None)

    if page_count is None:
        emit("page_count_unknown", "The physical page count was not supplied.")
    else:
        _validate(page_count, "index", "page_count")
        if page_count != expected:
            emit("page_count_mismatch", f"Expected {expected} physical page(s), found {page_count}.",
                 expected=expected, actual=page_count)
    pages = {p["page"]: p for p in records["page"]}
    grid_pages = {layout["page"] for layout in layouts}
    for kind in ("page", "layout"):
        if not records[kind]:
            emit("telemetry_missing", f"No v2 {kind} telemetry was found.")
    if pages and grid_pages:
        for page in sorted(pages.keys() - grid_pages):
            emit("telemetry_missing", "The page has no layout telemetry.", page)
        for page in sorted(grid_pages - pages.keys()):
            emit("telemetry_missing", "The layout page has no page telemetry.", page)
    if page_count and (pages or grid_pages):
        missing = page_count - sum(p <= page_count for p in pages.keys() | grid_pages)
        if missing:
            emit("telemetry_missing", f"{missing} rendered page(s) have no telemetry.")
    for p in records["page"]:
        if p["style_overridden"]:
            emit("style_override_used", "The poster uses a smaller font or margin than its preset.", p["page"])
    for title in records["title"]:
        ratio = title["height_ratio"]
        if title["overflow_x"] or ratio > rules["title"]["max_height_ratio"]:
            emit("title_overflow", f"The title extends horizontally or occupies too much of the page ({ratio:.1%}).",
                 title["page"], height_ratio=ratio, overflow_x=title["overflow_x"])
    for section in records["section"]:
        page, name, height = section["page"], section["title"], section["body_height_pt"]
        if section["overflow_x"]:
            emit("section_overflow_x", f"Section {name!r} exceeds its width.", page, title=name)
        if section["empty"] or height <= FIT_EPSILON_PT:
            emit("empty_section", f"Section {name!r} has no measurable content.", page, title=name, body_height_pt=height)
    for card in records["card-overflow"]:
        emit("card_overflow_x", "Card {card_index} in {component} exceeds its content width at "
             "({x_pt:.1f}, {y_pt:.1f}) pt.".format(**card), card["page"],
             **{k: card[k] for k in ("component", "card_index", "x_pt", "y_pt")})
    _check_section_coverage(layouts, records["section"], emit)
    for layout in layouts:
        page = layout["page"]
        finding = partial(emit, page=page)
        _check_fit(layout, pages.get(page), rules["flow"]["compression_tolerance_pt"], finding)
        _check_balance(layout, rules, finding)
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
        page_count = report["summary"]["page_count"] or "unknown"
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
        source = sys.stdin.read() if str(args.telemetry) == "-" else args.telemetry.read_text("utf-8")
        records = parse_telemetry(json.loads(source))
        report = check_geometry(records, load_rules(args.rules), profile=args.profile, page_count=args.page_count)
    except (OSError, UnicodeError, json.JSONDecodeError, TelemetryError) as exc:
        return report_error(str(exc), args.format)
    return finish(report, args)


if __name__ == "__main__":
    raise SystemExit(main())
