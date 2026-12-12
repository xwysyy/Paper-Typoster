"""Compile and inspect arrows in prose and raw text inside a poster grid."""

from collections import Counter
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
POSTER = """\
#import "paper-typoster.typ": *

#let shared-font = "DejaVu Sans Mono"
#let fonts = if sys.inputs.at("fonts") == "dictionary" {
  (
    font: (name: "Libertinus Serif", covers: "latin-in-cjk"),
    code-font: (name: shared-font),
  )
} else {
  (font: shared-font, code-font: shared-font)
}

#show: paper-typoster.with(
  paper: (width: 720pt, height: 900pt),
  heading-font: "Libertinus Serif",
  ..fonts,
)

#poster-grid(columns: 1, poster-section[Operators][
  #text(fill: rgb("#123456"))[<= -> => --> \\<-- <==> |->]

  #text(fill: rgb("#234567"))[`<= -> => --> <-- <==> |->`]

  #text(fill: rgb("#345678"), raw("<= -> => --> <-- <==> |->", block: true))

  #context {
    // Mono controls have the same number of characters and should give
    // the same dimensions even before Typst places the raw text.
    let inline = measure(raw("<= -> => --> <-- <==> |->"))
    let inline-control = measure(raw("AB CD EF GHI JKL MNOP QRS"))
    assert(calc.abs(inline.width - inline-control.width) < 0.01pt)
    let block = measure(raw("<= -> => --> <-- <==> |->", block: true), width: 300pt)
    let block-control = measure(raw("AB CD EF GHI JKL MNOP QRS", block: true), width: 300pt)
    assert(calc.abs(block.height - block-control.height) < 0.01pt)
  }
])
"""


@unittest.skipUnless(shutil.which("typst"), "requires Typst")
class RawArrowTest(unittest.TestCase):
    def test_operators_compile_and_render_under_dictionary_and_shared_fonts(self):
        for mode in ("dictionary", "shared"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / "arrows.svg"
                result = subprocess.run(
                    ["typst", "compile", "--root", str(ROOT), "--ignore-system-fonts",
                     "--input", f"fonts={mode}", "-", str(output)],
                    input=POSTER, text=True, capture_output=True, cwd=ROOT,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                glyphs = Counter(element.get("fill") for element in ET.parse(output).iterfind(".//{*}use"))
                self.assertEqual(glyphs["#123456"], 7, "one arrow glyph per prose operator")
                self.assertEqual(glyphs["#234567"], 19, "literal inline code")
                self.assertEqual(glyphs["#345678"], 19, "literal block code")
