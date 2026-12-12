from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
RENDER = ROOT / "scripts" / "render-visuals"
render_main = runpy.run_path(str(RENDER))["main"]
adopt = runpy.run_path(str(ROOT / "scripts" / "adopt-baseline"))["adopt"]
PNG = runpy.run_path(str(ROOT / "scripts" / "compare-png"))
EXPECTED = {
    "poster-sky-clean.png", "poster-sunset-classic.png", "theme-sky-clean.png",
    "theme-sunset-clean.png", "theme-sunset-classic.png", "theme-forest-clean.png",
    "theme-midnight-clean.png", "theme-violet-clean.png", "theme-graphite-clean.png",
}


class RenderVisualsTest(unittest.TestCase):
    def setUp(self):
        self.workspace = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.output = self.workspace / "visual-current"
        image = self.workspace / "fixture.png"
        PNG["write_rgba_png"](image, 1, 1, b"\x12\x34\x56\xff")
        self.image = image.read_bytes()

    def render(self, *flags, fail="", barrier=None):
        self.calls = []
        self.stderr = StringIO()

        def typst(command, *, cwd, check):
            self.assertEqual(cwd, ROOT)
            self.assertTrue(check)
            self.calls.append(command)
            if barrier and len(self.calls) <= barrier.parties:
                barrier.wait()
            target = Path(command[-1])
            if target.name == fail:
                raise subprocess.CalledProcessError(9, command)
            target.write_bytes(self.image)

        with (patch.object(subprocess, "run", typst), redirect_stdout(StringIO()),
              redirect_stderr(self.stderr)):
            return render_main([str(self.output), *flags])

    def test_baseline_and_readme_previews_match_the_visual_set(self):
        baseline = ROOT / "tests/visual-baseline"
        self.assertEqual({path.name for path in baseline.glob("*.png")}, EXPECTED)
        preview = re.compile(
            r"!\[[^\]]*\]\(https://raw\.githubusercontent\.com/xwysyy/Paper-Typoster/"
            r"([0-9a-f]{40}|(?:refs/tags/)?v?\d+\.\d+\.\d+)/tests/visual-baseline/"
            r"theme-sunset-(clean|classic)\.png\)"
        )
        english, chinese = (preview.findall((ROOT / file).read_text(encoding="utf-8"))
                            for file in ("README.md", "README-zh.md"))
        self.assertEqual(english, chinese)
        self.assertEqual([style for _, style in english], ["clean", "classic"])
        self.assertEqual(len({ref for ref, _ in english}), 1)

    def test_parallel_render_publishes_complete_ci_set_with_requested_ppi(self):
        self.output.mkdir()
        (self.output / "poster-sky-clean.png").write_bytes(b"old image")
        # A serial implementation would time out waiting for the other compilers.
        status = self.render("--jobs", "3", "--ppi", "36", barrier=Barrier(3, timeout=5))
        self.assertEqual(status, 0, self.stderr.getvalue())
        self.assertEqual({path.name for path in self.output.iterdir()}, EXPECTED)
        self.assertTrue(all(path.read_bytes() == self.image for path in self.output.iterdir()))
        self.assertEqual(len(self.calls), len(EXPECTED))
        for job in self.calls:
            with self.subTest(job=job):
                target = Path(job[-1])
                self.assertEqual(job[:2], ["typst", "compile"])
                self.assertEqual(Path(job[job.index("--root") + 1]).resolve(), ROOT)
                self.assertEqual(job[job.index("--ppi") + 1], "36")
                self.assertIn("visual-ci=true", job)
                if target.stem.startswith("theme-"):
                    _, theme, style = target.stem.split("-")
                    self.assertIn(f"theme={theme}", job)
                    self.assertIn(f"style={style}", job)
                    self.assertIn("examples/theme-preview.typ", job)

    def test_invalid_job_count(self):
        result = subprocess.run([sys.executable, RENDER, self.output, "--jobs", "0"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--jobs", result.stderr)
        self.assertFalse(self.output.exists())

    def test_failed_late_render_preserves_previous_output(self):
        self.output.mkdir()
        previous = self.output / "poster-sky-clean.png"
        previous.write_bytes(b"previous generation")
        for flags in ((), ("--jobs", "3")):
            with self.subTest(flags=flags):
                self.assertEqual(self.render(*flags, fail="theme-graphite-clean.png"), 9)
                self.assertEqual(list(self.output.iterdir()), [previous])
                self.assertEqual(previous.read_bytes(), b"previous generation")
                self.assertEqual(list(self.workspace.glob(".visual-current.render-*")), [])

    def test_unrelated_output_data_is_preserved(self):
        self.output.mkdir()
        unrelated = self.output / "notes.txt"
        unrelated.write_text("keep this")
        self.assertEqual(self.render(), 1)
        self.assertIn("outside the visual set", self.stderr.getvalue())
        self.assertEqual(list(self.output.iterdir()), [unrelated])
        self.assertEqual(unrelated.read_text(), "keep this")

    def test_adoption_checks_complete_png_streams_before_replacement(self):
        def download(command, *, cwd, check):
            self.assertEqual(command[:-1],
                             ["gh", "run", "download", "42", "--name", "visual-current", "--dir"])
            staged = Path(command[-1])
            for name in EXPECTED:
                (staged / name).write_bytes(self.image)
            (staged / previous.name).write_bytes(self.image[:-1])

        self.output.mkdir()
        previous = self.output / "poster-sky-clean.png"
        previous.write_bytes(b"old")
        with patch.object(subprocess, "run", download), self.assertRaises(ValueError):
            adopt("42", self.output)
        self.assertEqual(list(self.output.iterdir()), [previous])
        self.assertEqual(previous.read_bytes(), b"old")

    def test_optional_decoder_matches_standard_library(self):
        sample = ROOT / "tests/visual-baseline/theme-sunset-clean.png"
        self.assertEqual(PNG["read_png"](sample), PNG["read_png"](sample, use_pillow=False))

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
