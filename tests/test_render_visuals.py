import base64
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
RENDER = ROOT / "scripts" / "render-visuals"
PNG = runpy.run_path(str(ROOT / "scripts" / "compare-png"))
EXPECTED = {
    "poster-sky-clean.png", "poster-sunset-classic.png", "theme-sky-clean.png",
    "theme-sunset-clean.png", "theme-sunset-classic.png", "theme-forest-clean.png",
    "theme-midnight-clean.png", "theme-violet-clean.png", "theme-graphite-clean.png",
}
FAKE_TYPST = """\
import base64
import json
import os
from pathlib import Path
import sys

args = sys.argv[1:]
target = Path(args[-1])
with Path(os.environ["PT_TEST_CALLS"]).open("a") as calls:
    print(json.dumps(args), file=calls)
if target.name == os.environ.get("PT_TEST_FAIL"):
    sys.exit(9)
target.write_bytes(base64.b64decode(os.environ["PT_TEST_PNG"]))
"""


class RenderVisualsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="paper-typoster-visual-test-")
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.output = self.workspace / "visual-current"
        self.calls = self.workspace / "calls.jsonl"
        image = self.workspace / "fixture.png"
        PNG["write_rgba_png"](image, 1, 1, b"\x12\x34\x56\xff")
        self.image = image.read_bytes()
        fake = self.workspace / "typst"
        fake.write_text(f"#!{sys.executable}\n{FAKE_TYPST}", encoding="utf-8")
        fake.chmod(0o755)
        self.env = dict(
            os.environ,
            PATH=f"{self.workspace}{os.pathsep}{os.environ['PATH']}",
            PT_TEST_CALLS=str(self.calls),
            PT_TEST_PNG=base64.b64encode(self.image).decode(),
        )

    def render(self, *flags, fail=""):
        return subprocess.run(
            [sys.executable, str(RENDER), str(self.output), *flags],
            cwd=self.workspace, capture_output=True, text=True,
            env=dict(self.env, PT_TEST_FAIL=fail),
        )

    def test_baseline_and_readme_previews_match_the_visual_set(self):
        baseline = ROOT / "tests/visual-baseline"
        self.assertEqual({path.name for path in baseline.glob("*.png")}, EXPECTED)
        for style in ("clean", "classic"):
            preview = ROOT / f"assets/preview-sunset-{style}.png"
            self.assertEqual(preview.read_bytes(), (baseline / f"theme-sunset-{style}.png").read_bytes())

    def test_publishes_complete_ci_set_with_requested_ppi(self):
        self.output.mkdir()
        (self.output / "poster-sky-clean.png").write_bytes(b"old image")
        result = self.render("--ppi", "36")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({path.name for path in self.output.iterdir()}, EXPECTED)
        self.assertTrue(all(path.read_bytes() == self.image for path in self.output.iterdir()))

        jobs = [json.loads(line) for line in self.calls.read_text().splitlines()]
        self.assertEqual(len(jobs), len(EXPECTED))
        for job in jobs:
            with self.subTest(job=job):
                target = Path(job[-1])
                self.assertEqual(job[0], "compile")
                self.assertEqual(Path(job[job.index("--root") + 1]).resolve(), ROOT)
                self.assertEqual(job[job.index("--ppi") + 1], "36")
                self.assertIn("visual-ci=true", job)
                if target.stem.startswith("theme-"):
                    _, theme, style = target.stem.split("-")
                    self.assertIn(f"theme={theme}", job)
                    self.assertIn(f"style={style}", job)
                    self.assertIn("examples/theme-preview.typ", job)

    def test_failed_late_render_preserves_previous_output(self):
        self.output.mkdir()
        previous = self.output / "poster-sky-clean.png"
        previous.write_bytes(b"previous generation")
        result = self.render(fail="theme-graphite-clean.png")
        self.assertEqual(result.returncode, 9)
        self.assertEqual(list(self.output.iterdir()), [previous])
        self.assertEqual(previous.read_bytes(), b"previous generation")
        self.assertEqual(list(self.workspace.glob(".visual-current.render-*")), [])

    def test_unrelated_output_data_is_preserved(self):
        self.output.mkdir()
        unrelated = self.output / "notes.txt"
        unrelated.write_text("keep this")
        result = self.render()
        self.assertEqual(result.returncode, 1)
        self.assertIn("outside the visual set", result.stderr)
        self.assertEqual(list(self.output.iterdir()), [unrelated])
        self.assertEqual(unrelated.read_text(), "keep this")

    def test_pixel_diff_reports_changes_and_writes_image(self):
        before = self.workspace / "before" / "sample.png"
        after = self.workspace / "after" / "sample.png"
        diff = self.workspace / "diff"
        PNG["write_rgba_png"](before, 1, 1, b"\0\0\0\xff")
        PNG["write_rgba_png"](after, 1, 1, b"\xff\xff\xff\xff")
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "compare-png"),
             str(before.parent), str(after.parent), "--diff-dir", str(diff)],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("1 differing pixels", result.stderr)
        self.assertEqual(PNG["read_png"](diff / before.name), (1, 1, b"\xff\0\0\xff"))
