"""Geometry policy and live Typst checks for the unified poster CLI."""

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEOMETRY = ROOT / "scripts/poster-check.py"
CHECK = ROOT / "scripts/poster-check"
spec = importlib.util.spec_from_file_location("poster_geometry", GEOMETRY)
geometry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geometry)


def telemetry(
    heights=(640, 640, 640),
    *,
    rendered=None,
    available=800,
    matrix=None,
    splits=(0, 1, 2, 3),
):
    """Return coherent geometry for a synthetic 1000 pt square page."""
    rendered = rendered or heights
    ncols = len(heights)
    matrix = matrix or [list(heights)] * ncols
    section_heights = [
        height
        for row, start, end in zip(matrix, splits, splits[1:])
        for height in row[start:end]
    ]
    widths = [300] * ncols if ncols == 3 else [380, 530]
    page = {
        "schema": "paper-typoster-page/v2",
        "page": 1,
        "page_width_pt": 1000,
        "page_height_pt": 1000,
        "margin_pt": {"left": 40, "right": 40, "top": 40, "bottom": 40},
        "page_fill_hex": "#ffffff",
        "skyll_hex": "#f4f9ff",
        "style_overridden": False,
        "has_footer": False,
        "style": "classic",
        "title_style": "plain",
        "header_style": "bar",
        "theme_name": "sky",
        "base_size_pt": 20,
        "default_base_size_pt": 20,
    }
    title = {
        "schema": "paper-typoster-title/v2",
        "title_style": "plain",
        "tint_bottom_pt": None,
        "page": 1,
        "x_pt": 40,
        "y_pt": 40,
        "width_pt": 920,
        "height_pt": 100,
        "height_ratio": 0.1,
        "page_height_pt": 1000,
        "overflow_x": False,
    }
    columns = []
    sections = []
    x = 40
    y = 960 - available
    for index, (natural, actual, width, start, end) in enumerate(zip(heights, rendered, widths, splits, splits[1:]), 1):
        columns.append({
            "index": index,
            "start": start,
            "end": end,
            "section_count": end - start,
            "x_pt": x,
            "y_pt": y,
            "width_pt": width,
            "natural_height_pt": natural,
            "rendered_height_pt": actual,
            "shortfall_vs_max_pt": max(heights) - natural,
            "fill_ratio": actual / available,
            "overflow_pt": max(0, actual - available),
        })
        yy = y
        for section in range(start, end):
            h = section_heights[section]
            sections.append({
                "schema": "paper-typoster-section/v2",
                "page": 1,
                "column": index,
                "header_style": "bar",
                "title": f"Section {section + 1}",
                "x_pt": x,
                "y_pt": yy,
                "width_pt": width,
                "height_pt": h,
                "body_height_pt": h - 30,
                "body_y_pt": yy + 30,
                "overflow_x": False,
                "empty": False,
            })
            yy += h
        x += width + 10

    high, low = max(rendered), min(rendered)
    state = "normal"
    if high > available:
        state = "overflow"
    elif rendered != heights:
        state = "compressed"
    layout = {
        "schema": "paper-typoster-layout/v2",
        "page": 1,
        "id": "main",
        "base_size_pt": 20,
        "column_count": ncols,
        "section_count": splits[-1],
        "balance": "min-max",
        "gutter_pt": 10,
        "section_gap_pt": 0,
        "col_widths_pt": widths,
        "grid_origin_pt": {"x": 40, "y": y},
        "layout_container_height_pt": available,
        "available_height_pt": available,
        "top_band_height_pt": 0,
        "top_band_page": None,
        "top_band_y_pt": None,
        "bottom_band_height_pt": 0,
        "bottom_band_page": None,
        "bottom_band_y_pt": None,
        "splits": list(splits),
        "section_heights_pt": section_heights,
        "section_heights_by_column_pt": matrix,
        "columns": columns,
        "fit": {
            "state": state,
            "max_fill_ratio": high / available,
            "min_fill_ratio": low / available,
            "range_ratio": (high - low) / available,
            "page_overflow_ratio": max(0, high - available) / 1000,
        },
    }
    return [page, title, layout, *sections]


class GeometryTest(unittest.TestCase):
    def check(self, values, profile="agent", page_count=1):
        return geometry.check_geometry(
            geometry.parse_telemetry(values), geometry.load_rules(), profile=profile, page_count=page_count,
        )

    def findings(self, values, **options):
        return {finding["type"]: finding for finding in self.check(values, **options)["diagnostics"]}

    def cli(self, values, *options):
        return subprocess.run(
            [sys.executable, "-B", GEOMETRY, "-", "--format", "json", *options],
            input=json.dumps(values), text=True, capture_output=True, cwd=ROOT,
        )

    def test_balanced_pass(self):
        result = self.cli(telemetry(), "--page-count", "1", "--profile", "agent")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["summary"]["status"], "pass")
        self.assertEqual(report["diagnostics"], [])

    def test_page_overflow(self):
        findings = self.findings(telemetry((840, 640, 640)))
        self.assertEqual(findings["page_overflow"]["action"], "trim_or_merge_sections")
        self.assertEqual(findings["page_overflow"]["severity"], "error")
        self.assertNotIn("invalid_fit_state", findings)

    def test_overflow_from_measurement_without_flag(self):
        values = telemetry((840, 640, 640))
        values[2]["fit"]["state"] = "normal"
        findings = self.findings(values)
        self.assertEqual(findings["page_overflow"]["severity"], "error")
        self.assertEqual(findings["invalid_fit_state"]["action"], "report_bug")

    def test_page_count_mismatch(self):
        findings = self.findings(telemetry(), page_count=2)
        self.assertEqual(findings["page_count_mismatch"]["details"], {"expected": 1, "actual": 2})
        self.assertEqual(findings["telemetry_missing"]["severity"], "error")

    def test_unbalanced_warns_human_and_fails_agent(self):
        values = telemetry((680, 320, 650))
        self.assertEqual(self.findings(values, profile="human")["column_imbalance"]["severity"], "warning")
        result = self.cli(values, "--page-count", "1", "--profile", "agent")
        self.assertEqual(result.returncode, 1)
        self.assertIn("rebalance_columns", result.stdout)

    def test_less_severe_balance_and_fill_warnings(self):
        findings = self.findings(telemetry((500, 360, 460)))
        for code in ("column_shortfall_warn", "column_range_warn", "low_fill_ratio"):
            with self.subTest(code=code):
                self.assertEqual(findings[code]["severity"], "warning")
        self.assertNotIn("column_imbalance", findings)

    def test_flow_compression(self):
        findings = self.findings(telemetry(rendered=(600, 640, 640)))
        self.assertEqual(findings["flow_compression"]["details"], {"column": 1, "compression_pt": 40})
        self.assertNotIn("invalid_fit_state", findings)

    def test_section_horizontal_overflow_and_empty_body(self):
        values = telemetry()
        values[3]["overflow_x"] = True
        values[4]["body_height_pt"] = 0.01
        findings = self.findings(values)
        self.assertEqual(findings["section_overflow_x"]["action"], "trim_or_wrap_wide_content")
        self.assertEqual(findings["empty_section"]["action"], "add_content")

    def test_title_overflow_by_height_or_flag(self):
        for height_ratio, overflow_x in ((0.29, False), (0.10, True)):
            with self.subTest(height_ratio=height_ratio, overflow_x=overflow_x):
                values = telemetry()
                values[0].update(style="clean", title_style="tinted")
                values[1].update(title_style="tinted", tint_bottom_pt=125, height_ratio=height_ratio,
                                 height_pt=height_ratio * 1000, overflow_x=overflow_x)
                finding = self.findings(values)["title_overflow"]
                self.assertEqual(finding["action"], "shorten_title_or_resize_logos")
                self.assertEqual(finding["severity"], "error")

    def test_style_override_profile_and_report_flags(self):
        values = telemetry()
        values[0]["style_overridden"] = True
        for options, severity, code in (
            ((), "warning", 0),
            (("--strict",), "warning", 1),
            (("--profile", "agent"), "error", 1),
            (("--profile", "agent", "--advisory"), "error", 0),
        ):
            with self.subTest(options=options):
                result = self.cli(values, "--page-count", "1", *options)
                self.assertEqual(result.returncode, code, result.stderr)
                finding, = json.loads(result.stdout)["diagnostics"]
                self.assertEqual((finding["type"], finding["severity"], finding["action"]),
                                 ("style_override_used", severity, "restore_preset_style"))

    def test_no_page_count_and_no_telemetry(self):
        for profile, severity in (("human", "warning"), ("agent", "error")):
            unknown = self.findings(telemetry(), profile=profile, page_count=None)["page_count_unknown"]
            self.assertEqual((unknown["severity"], unknown["action"]), (severity, "pass_page_count"))
        missing = self.findings([])["telemetry_missing"]
        self.assertEqual((missing["severity"], missing["action"]), ("error", "use_poster_grid"))

    def test_grid_checks_section_counts_in_each_column(self):
        missing_section = telemetry()[:-1]
        reassigned_section = telemetry()
        reassigned_section[3].update(column=2, x_pt=reassigned_section[4]["x_pt"])
        for values, actual in ((missing_section, [1, 1, 0]), (reassigned_section, [0, 2, 1])):
            with self.subTest(actual=actual):
                result = self.cli(values, "--page-count", "1")
                self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
                finding, = json.loads(result.stdout)["diagnostics"]
                self.assertEqual((finding["type"], finding["severity"]), ("telemetry_missing", "error"))
                self.assertEqual(finding["details"]["expected_by_column"], [1, 1, 1])
                self.assertEqual(finding["details"]["actual_by_column"], actual)

    def test_invalid_fit_state_with_falsified_ratios(self):
        values = telemetry()
        values[2]["fit"]["page_overflow_ratio"] = .10
        self.assertEqual(self.findings(values)["invalid_fit_state"]["severity"], "error")

    def test_asymmetric_alternative_uses_destination_width_and_fit(self):
        matrix = [[500, 220, 600], [500, 100, 600]]
        values = telemetry((500, 700), splits=(0, 1, 3), matrix=matrix)
        finding = self.findings(values)["alternative_split_available"]
        self.assertEqual(finding["severity"], "warning")
        self.assertEqual(finding["details"]["splits"], [0, 2, 3])
        self.assertEqual(finding["details"]["column_heights_pt"], [720, 600])
        self.assertAlmostEqual(finding["details"]["range_drop_ratio"], .40)
        values = telemetry((500, 700), splits=(0, 1, 3), matrix=matrix, available=705)
        self.assertNotIn("alternative_split_available", self.findings(values))

    def test_rules_override_is_partial_and_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            rules = Path(directory) / "rules.toml"
            rules.write_text("[page]\nexpected_count = 2\n", encoding="utf-8")
            code = self.cli(telemetry(), "--rules", str(rules), "--page-count", "1").returncode
            self.assertEqual(code, 1)
            self.assertEqual(geometry.load_rules(rules)["shortfall"]["fail"]["abs_em"], 12.0)
            rules.write_text("[page]\nexpected_cout = 2\n", encoding="utf-8")
            code = self.cli(telemetry(), "--rules", str(rules), "--page-count", "1").returncode
            self.assertEqual(code, 2)

    def test_fail_closed_on_invalid_schema_data(self):
        for index, key, value, expected in (
            (2, "schema", "paper-typoster-layout/v999", "unsupported"),
            (0, "page_height_pt", float("inf"), "finite"),
            (0, "base_size_pt", True, "finite"),
            (0, "style", "tinted", "style"),
            (0, "title_style", "clean", "title_style"),
            (0, "header_style", "plain", "header_style"),
            (1, "title_style", "open", "title_style"),
            (1, "tint_bottom_pt", 125, "tint_bottom_pt"),
            (1, "height_pt", -2, "at least"),
            (2, "splits", [0, 2, 1, 3], "partition"),
            (2, "splits", [0, 1, 1, 3], "partition"),
            (2, "splits", [0, 1, 2, 4], "partition"),
            (2, "fit", {"state": "tight"}, "state"),
        ):
            with self.subTest(index=index, key=key, value=value):
                values = telemetry()
                values[index][key] = value
                result = self.cli(values, "--advisory", "--page-count", "1")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(expected, json.loads(result.stdout)["error"])

    def test_tinted_title_needs_a_boundary_inside_its_box(self):
        for bottom in (None, 39, 141):
            with self.subTest(bottom=bottom):
                values = telemetry()
                values[1].update(title_style="tinted", tint_bottom_pt=bottom)
                with self.assertRaisesRegex(geometry.TelemetryError, "tint_bottom_pt"):
                    geometry.parse_telemetry(values)

    def test_missing_required_field_and_untyped_metadata(self):
        values = telemetry()
        del values[0]["has_footer"]
        with self.assertRaisesRegex(geometry.TelemetryError, "has_footer is required"):
            geometry.parse_telemetry(values)
        with self.assertRaisesRegex(geometry.TelemetryError, "schema is required"):
            geometry.parse_telemetry([{"value": "arbitrary"}])


@unittest.skipUnless(shutil.which("typst"), "Typst is required for live checker tests")
class LiveTypstTest(unittest.TestCase):
    def check(self, source, *options, expected_code=None):
        result = subprocess.run(
            [CHECK, source, "--format", "json", "--ppi", "24", *options],
            text=True, capture_output=True, cwd=ROOT,
        )
        if expected_code is not None:
            self.assertEqual(result.returncode, expected_code, result.stderr + result.stdout)
        else:
            self.assertIn(result.returncode, (0, 1), result.stderr + result.stdout)
        report = json.loads(result.stdout)
        return {finding["type"]: finding for finding in report["diagnostics"]}

    def test_invalid_posters_report_the_matching_panic(self):
        cases = (
            ('poster-grid(balance: "average", [Text])', "poster-grid: balance must be"),
            ('poster-grid(columns: (1fr, 0fr), [Text])', "poster-grid: columns must be"),
            ('poster-grid(gutter: -1pt, [Text])', "poster-grid: gutter and section-gap must be nonnegative"),
            ('poster-grid(section-gap: -1pt, [Text])', "poster-grid: gutter and section-gap must be nonnegative"),
            ('poster-section([Title], [Text], header-style: "ribbon")', "paper-typoster: header-style must be"),
            ('poster-section[Empty][]', "poster-section: body must not be empty"),
            ('stat-strip(metric([42], none))', "metric requires nonempty label"),
            ('textbox()', "textbox requires at least one body"),
            ('textbox(width: 10pt, gutter: 10pt, [A], [B])', "textbox: gutter leaves no space"),
            ('show: paper-typoster.with(style: "minimal")', "paper-typoster: style must be"),
            ('show: paper-typoster.with(title-style: "bar")', "paper-typoster: title-style must be"),
            ('show: paper-typoster.with(theme: "unknown")', "unknown Paper-Typoster theme"),
            ('show: paper-typoster.with(theme: (sea: black, sky: silver, skyll: luma(247), paper: white))',
             "Paper-Typoster theme dictionary is missing field `page-fill`"),
            *((f'show: paper-typoster.with(theme: themes.sky + ({field}: {value}))',
               f"Paper-Typoster theme field `{field}` requires a color")
              for field, value in (("page-fill", "none"), ("page-fill", "auto"), ("paper", "42"))),
        )
        for code, message in cases:
            with self.subTest(code=code):
                result = subprocess.run(
                    ["typst", "compile", "--root", ROOT, "--diagnostic-format", "short", "-", "-"],
                    input=f'#import "/paper-typoster.typ": *\n#{code}\nPoster\n', cwd=ROOT,
                    text=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                )
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("panicked with: " + message, result.stderr)

    def test_live_uneven_probe(self):
        findings = self.check("tests/poster-layout-probe.typ", "--profile", "agent", expected_code=1)
        self.assertEqual(findings["column_imbalance"]["severity"], "error")

    def test_live_overflow_probe(self):
        findings = self.check("tests/fixtures/overflow.typ", "--profile", "agent", expected_code=1)
        self.assertEqual(findings["page_overflow"]["severity"], "error")

    def test_live_layouts_with_repeated_ids_check_their_own_sections(self):
        source = """
#import "paper-typoster.typ": *
#show: paper-typoster.with(
  paper: (width: 640pt, height: 680pt),
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
)
#poster-grid(columns: 2,
  poster-section[First][Body in the first column.],
  [Ordinary content without a section record.],
)
#poster-section[Outside][A standalone section between two grids.]
#poster-grid(columns: 2,
  poster-section[Second][Body in the first column.],
  pad(x: 6pt, poster-section[Third][A padded section in the second column.]),
)
"""
        result = subprocess.run(
            ["typst", "eval", "--root", ROOT, "--in", "-", "--format", "json",
             "query(selector.or(<paper-typoster-page>, <paper-typoster-layout>, "
             "<paper-typoster-section>)).map(m => m.value)"],
            input=source, text=True, capture_output=True, cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        records = geometry.parse_telemetry(json.loads(result.stdout))
        first, second = records["layout"]
        self.assertEqual(first["id"], second["id"])
        report = geometry.check_geometry(records, geometry.load_rules(), profile="agent", page_count=1)
        missing, = [finding for finding in report["diagnostics"] if finding["type"] == "telemetry_missing"]
        self.assertEqual(missing["severity"], "error")
        self.assertEqual(missing["details"]["grid_origin_pt"], first["grid_origin_pt"])
        self.assertEqual(missing["details"]["actual_by_column"], [1, 0])

    def test_live_pixel_regions(self):
        for name, outcome, level in (
            ("edge", "edge_ink", "warning"),
            ("gutter", "gutter_ink", "warning"),
            ("hollow", "hollow_section", "warning"),
            ("stray", "render_telemetry_mismatch", "error"),
        ):
            with self.subTest(name=name):
                findings = self.check(f"tests/fixtures/pixel-{name}.typ", "--pixels")
                self.assertIn(outcome, findings)
                self.assertEqual(findings[outcome]["severity"], level)


if __name__ == "__main__":
    unittest.main()
