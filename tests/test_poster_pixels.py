"""Live pixel regressions through the one-command poster checker."""

import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PixelCountTest(unittest.TestCase):
    def test_overlapping_margins_blank_boundaries_and_alpha_tolerance(self):
        check_pixels = runpy.run_path(str(ROOT / "scripts/poster-check"))["check_page_pixels"]
        write_png = runpy.run_path(str(ROOT / "scripts/compare-png"))["write_rgba_png"]
        page = {
            "page": 1, "page_width_pt": 30, "page_height_pt": 24, "base_size_pt": 10,
            "margin_pt": dict.fromkeys(("left", "top", "right", "bottom"), 6),
            "page_fill_hex": "#ffffff", "skyll_hex": None, "has_footer": False,
        }
        section = {
            "page": 1, "column": None, "title": "Sample",
            "x_pt": 10, "y_pt": 10, "width_pt": 10, "height_pt": 2,
            "body_y_pt": 10, "body_height_pt": 2,
        }
        records = {"section": [section], "title": [], "layout": []}
        white, black = bytes([255] * 4), bytes([0, 0, 0, 255])
        rows = [white * 30] * 24
        rows[0] = black * 30  # The top corners also belong to the side margins.
        # Padded section covers x=[8, 22), y=[6, 16). Both boundary rows are blank.
        rows[7] = white * 4 + black * 22 + white * 4
        rows[10] = white * 10 + black * 4 + white * 16
        rows[17] = white * 4 + bytes([255, 255, 255, 238]) * 15 + bytes([255, 255, 255, 239]) * 11
        report = {"profile": "agent", "diagnostics": []}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "page.png"
            write_png(path, 30, 24, b"".join(rows))
            check_pixels(report, records, page, path, 1)
        counts = {item["type"]: item["details"]["ink_pixels"] for item in report["diagnostics"]}
        self.assertEqual(counts, {"edge_ink": 30, "render_telemetry_mismatch": 8 + 15, "hollow_section": 4})


POSTER = """
#import "@preview/paper-typoster:0.2.0": *
#show: paper-typoster.with(
  paper: (width: 480pt, height: 480pt),
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
  theme: PALETTE,
)
"""


@unittest.skipUnless(shutil.which("typst"), "Typst is required for pixel checks")
class PixelTest(unittest.TestCase):
    def check_poster(self, content, palette='"sky"'):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "packages/preview/paper-typoster/0.2.0"
            package.parent.mkdir(parents=True)
            package.symlink_to(ROOT, target_is_directory=True)
            source = root / "poster.typ"
            source.write_text(POSTER.replace("PALETTE", palette) + content, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, ROOT / "scripts/poster-check", source, "--package-path", root / "packages",
                 "--profile", "agent", "--ppi", "72", "--format", "json"],
                capture_output=True, text=True, check=False,
            )
            report = json.loads(result.stdout)
        self.assertIn(result.returncode, (0, 1), report)
        return result.returncode, report["diagnostics"]

    def test_tinted_title_only_exempts_the_painted_margins(self):
        poster = """
#poster-title([Drift], title-style: "tinted")
#poster-grid(columns: 1, poster-section[Samples][
  MARK
  Four samples.
])
"""
        for mark in ("", "#place(top + right, dx: 34pt, rect(width: 16pt, height: 8pt, fill: black))"):
            with self.subTest(mark=mark):
                status, diagnostics = self.check_poster(poster.replace("MARK", mark))
                errors = {item["type"] for item in diagnostics if item["severity"] == "error"}
                self.assertEqual(status, int(bool(mark)), diagnostics)
                self.assertEqual(errors, {"edge_ink"} if mark else set())

    def test_tinted_title_does_not_hide_oversized_text_or_logos(self):
        for title in ('[UnbreakableWord]', '[Drift], left-logo: rect(width: 400pt, height: 20pt)',
                      '[Drift], right-logo: rect(width: 50pt, height: 150pt)'):
            with self.subTest(title=title):
                status, diagnostics = self.check_poster(f"""
#poster-title({title})
#poster-grid(columns: 1, poster-section[Samples][Four samples.])
""")
                self.assertEqual(status, 1, diagnostics)
                self.assertIn("title_overflow", {item["type"] for item in diagnostics})

    def test_user_metadata_does_not_enter_the_checker(self):
        status, diagnostics = self.check_poster("""
#metadata((name: "specimens", count: 4)) <custom>
#poster-grid(columns: 1, poster-section[Measurements][Four samples were measured.])
""")
        self.assertEqual(status, 0, diagnostics)

    def test_standalone_section_has_pixel_coverage(self):
        status, diagnostics = self.check_poster("""
#poster-grid(columns: 1, poster-section[Measurements][Four samples were measured.])
#poster-section[Standalone][A section following the grid retains its own bounding box.]
""")
        self.assertEqual(status, 0, diagnostics)

    def test_vertical_overhang_has_pixel_coverage(self):
        status, diagnostics = self.check_poster("""
#poster-grid(columns: 1, poster-section[Measurements][
  #block(width: 100%, height: 60pt, {
    [A descender-sized ink mark extends below the measured block.]
    place(bottom + left, dx: 24pt, dy: 10pt, rect(width: 28pt, height: 2pt, fill: black))
  })
])
""")
        self.assertEqual(status, 0, diagnostics)

    def test_ink_in_eight_point_gutter(self):
        status, diagnostics = self.check_poster("""
#poster-grid(
  columns: 2, gutter: 8pt,
  poster-section[Left][
    #place(top + left, dx: 100% + 2pt, dy: 16pt, rect(width: 4pt, height: 22pt, fill: black))
    A black mark sits in the middle of the gap.
  ],
  poster-section[Right][The adjacent column also contains text.],
)
""")
        errors = {item["type"] for item in diagnostics if item["severity"] == "error"}
        self.assertEqual(status, 1, diagnostics)
        self.assertEqual(errors, {"gutter_ink"})

    def test_card_overflow_is_reported_at_the_placed_width(self):
        poster = """
#poster-grid(
  columns: COLUMNS,
  poster-section[Set][Data.],
  poster-section[Types][
    #textbox(
      [P

        #grid(columns: (46pt, 42pt), [Format], [Budget])
      ],
      [No],
    )
    Grid labels should fit.
  ],
)
"""
        for columns, expected in (("2", 1), ("(1fr, 5fr)", 0)):
            with self.subTest(columns=columns):
                status, diagnostics = self.check_poster(poster.replace("COLUMNS", columns))
                overflows = [item for item in diagnostics if item["type"] == "card_overflow_x"]
                self.assertEqual(len(overflows), expected, diagnostics)
                self.assertEqual(status, expected, diagnostics)
                if expected:
                    errors = {item["type"] for item in diagnostics if item["severity"] == "error"}
                    self.assertEqual(errors, {"card_overflow_x"})
                    self.assertEqual(overflows[0]["page"], 1)
                    self.assertEqual(overflows[0]["details"]["component"], "textbox")
                    self.assertEqual(overflows[0]["details"]["card_index"], 1)

    def test_hollow_tinted_cards_ignore_fill_and_corner_antialiasing(self):
        for tint in ("#33669966", "#113355"):
            with self.subTest(tint=tint):
                status, diagnostics = self.check_poster("""
#poster-grid(columns: 1,
  poster-section[Hollow][#textbox(radius: 2em)[#block(height: 74pt)]],
  poster-section[Legible][#textbox(radius: 2em)[#red[Real ink]]],
)
""", palette=f'themes.sky + (skyll: rgb("{tint}"))')
                hollow = [item["details"]["title"] for item in diagnostics if item["type"] == "hollow_section"]
                self.assertEqual(status, 1, diagnostics)
                self.assertEqual(hollow, ["Hollow"])
