"""Check title bleed, physical logo/footer slots and heading spacing in Typst."""

import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
READ_PNG = runpy.run_path(str(ROOT / "scripts/compare-png"))["read_png"]

POSTER = """\
#import "/paper-typoster.typ": *
#show: paper-typoster.with(
  paper: (width: 600pt, height: 540pt),
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
  title: [Field study],
  OPTIONS
)
#poster-grid(columns: 1, poster-section[Results][Measurements.])
"""
QUERY = (
    "query(selector.or(<paper-typoster-page>, <paper-typoster-title>, "
    "<paper-typoster-layout>, <paper-typoster-section>)).map(m => m.value)"
)

RTL_SLOTS = """\
#import "/paper-typoster.typ": *
#let lang = sys.inputs.at("lang")
#let dir = ("auto": auto, "ltr": ltr, "rtl": rtl).at(sys.inputs.at("dir"))
#let marker(tag, width, wording) = box(width: width, height: 15pt, align(start, context [
  #metadata((name: tag, x: here().position().x.pt(), dir: repr(text.dir), lang: text.lang)) <probe>
  #wording
]))
#set text(dir: dir)
#show: paper-typoster.with(
  paper: (width: 600pt, height: 420pt),
  lang: lang,
  title: marker("title", 80pt, [Title]),
  left-logo: marker("left logo", 34pt, []),
  right-logo: marker("right logo", 50pt, []),
  footer-left: marker("left footer", 66pt, [Left]),
  footer-right: marker("right footer", 66pt, [Right]),
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
  code-font: "DejaVu Sans Mono",
)
#poster-section[Introduction][Body.]
"""

OPEN_HEADER = """\
#import "/paper-typoster.typ": *
#show: paper-typoster.with(
  paper: (width: 420pt, height: 400pt),
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
  code-font: "DejaVu Sans Mono",
  header-style: "open",
)
#poster-section[Sampling pyg][Body.]
"""


@unittest.skipUnless(shutil.which("typst"), "Typst is required for live layout tests")
class PosterGeometryTest(unittest.TestCase):
    def run_typst(self, source, command, *args):
        result = subprocess.run(
            ["typst", command, "--ignore-system-fonts", "--root", ROOT, *args],
            input=source,
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_partition_keeps_taller_but_better_balanced_fits(self):
        # Equal counts cap the tallest column at 8pt. The 9/4/4 split
        # beats 2/7/8 on range when the extra point is available.
        cases = self.run_typst("", "eval", "--format", "json", """{
            import "/src/poster.typ": _partition
            let heights = ((1pt, 1pt, 7pt, 4pt, 4pt),) * 3
            (_partition(heights, 0pt, 9pt, "min-max"),
             _partition(heights, 0pt, 9pt, "min-range"),
             _partition(heights, 0pt, 7pt, "min-range"))
        }""")
        self.assertEqual(json.loads(cases), [[0, 2, 3, 5], [0, 3, 4, 5], [0, 2, 3, 5]])

    def test_presets_and_independent_overrides(self):
        for options, preset, title, header in (
            ("", "clean", "tinted", "open"),
            ('style: "classic"', "classic", "plain", "bar"),
            ('style: "clean", title-style: "plain"', "clean", "plain", "open"),
            ('style: "classic", title-style: "tinted"', "classic", "tinted", "bar"),
            ('header-style: "bar"', "clean", "tinted", "bar"),
            ('style: "classic", header-style: "open"', "classic", "plain", "open"),
        ):
            with self.subTest(options=options):
                source = POSTER.replace("OPTIONS", options)
                page, band, _, section = json.loads(self.run_typst(source, "eval", "--in", "-", QUERY))
                self.assertEqual((page["style"], page["title_style"], page["header_style"]),
                                 (preset, title, header))
                self.assertEqual((band["title_style"], section["header_style"]), (title, header))
                self.assertEqual(band["tint_bottom_pt"] is None, title == "plain")
                self.assertFalse(page["style_overridden"])

    def test_wrapping_can_leave_an_oversized_word_in_the_title(self):
        for text, overflow in (("An ExtraordinaryUnbreakableWord", True), ("A field study of rainfall", False)):
            with self.subTest(text=text):
                source = POSTER.replace("Field study", text).replace("OPTIONS", "")
                _, title, _, _ = json.loads(self.run_typst(source, "eval", "--in", "-", QUERY))
                self.assertEqual(title["overflow_x"], overflow)

    def test_tint_bleeds_to_three_edges_without_moving_the_grid(self):
        for margin in ("auto", "60pt", "(left: 11%, right: 83pt, top: 52pt, bottom: 46pt)"):
            with self.subTest(margin=margin), tempfile.TemporaryDirectory() as directory:
                source = POSTER.replace("OPTIONS", f"margin: {margin}")
                plain = POSTER.replace("OPTIONS", f'margin: {margin}, title-style: "plain"')
                _, title, grid, _ = json.loads(self.run_typst(source, "eval", "--in", "-", QUERY))
                _, reference, other_grid, _ = json.loads(self.run_typst(plain, "eval", "--in", "-", QUERY))
                self.assertEqual(title["height_pt"], reference["height_pt"])
                self.assertEqual(grid["grid_origin_pt"], other_grid["grid_origin_pt"])
                bottom = int(title["tint_bottom_pt"])
                self.assertLess(bottom, title["y_pt"] + title["height_pt"])
                image = Path(directory) / "tinted.png"
                self.run_typst(source, "compile", "--ppi", "72", "-", image)
                width, _, pixels = READ_PNG(image)
                white = bytes.fromhex("ffffff")

                def rgb(x, y):
                    offset = 4 * (y * width + x)
                    return pixels[offset:offset + 3]

                for x in (0, width - 1):
                    self.assertLess(rgb(x, 0)[0], rgb(x, bottom // 2)[0])
                    self.assertLess(rgb(x, bottom // 2)[0], rgb(x, bottom - 2)[0])
                    self.assertNotEqual(rgb(x, bottom - 2), white)
                    self.assertEqual(rgb(x, bottom + 1), white)
                self.assertEqual(rgb(0, 0), rgb(width // 2, 0))
                self.assertEqual(rgb(0, 0), rgb(width - 1, 0))

    def test_edge_slots_stay_physical_and_keep_the_text_direction(self):
        for lang, direction in (("ar", "auto"), ("en", "rtl"), ("ar", "ltr")):
            with self.subTest(lang=lang, direction=direction):
                values = self.run_typst(
                    RTL_SLOTS, "eval", "--input", f"lang={lang}", "--input", f"dir={direction}",
                    "--in", "-", "query(<probe>).map(m => m.value)",
                )
                slots = {value["name"]: value for value in json.loads(values)}
                for kind in ("logo", "footer"):
                    self.assertLess(slots[f"left {kind}"]["x"], 150)
                    self.assertGreater(slots[f"right {kind}"]["x"], 450)
                for name in ("title", "left footer", "right footer"):
                    self.assertEqual(slots[name]["lang"], lang)
                    self.assertEqual(slots[name]["dir"], direction)

    def test_open_rule_clears_rendered_heading_descenders(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "open.png"
            self.run_typst(OPEN_HEADER, "compile", "--ppi", "144", "-", image)
            width, height, pixels = READ_PNG(image)

        # Both heading and rule use blue ink. A continuous blue span
        # across one fifth of the page can only belong to the rule.
        rule_run = b"\x01" * (width // 5)
        title_rows = []
        for y in range(height):
            row = pixels[4 * y * width:4 * (y + 1) * width]
            blue = bytes(b - r > 22 and r < 210 for r, b in zip(row[::4], row[2::4]))
            if rule_run in blue:
                self.assertTrue(title_rows, "the heading must have visible blue glyphs")
                self.assertGreaterEqual(y - title_rows[-1] - 1, 4, "expected at least 2 pt of clear space")
                break
            if 1 in blue:
                title_rows.append(y)
        else:
            self.fail("the open header rule must have visible blue ink")


if __name__ == "__main__":
    unittest.main()
