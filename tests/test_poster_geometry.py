"""Check physical title/footer slots and open-header spacing in Typst."""

import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
READ_PNG = runpy.run_path(str(ROOT / "scripts/compare-png"))["read_png"]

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
