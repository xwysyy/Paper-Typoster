import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "0.2.0"
MANIFEST = """\
[package]
name = "paper-typoster"
version = "0.2.0"
entrypoint = "paper-typoster.typ"
license = "MIT"
compiler = "0.15.0"
exclude = []

[template]
path = "template"
entrypoint = "main.typ"
thumbnail = "thumbnail.png"
"""
README = """\
# Paper-Typoster

`typst init @preview/paper-typoster:0.2.0`

![Preview](https://raw.githubusercontent.com/xwysyy/Paper-Typoster/v0.2.0/assets/preview.png)

[MIT](./LICENSE)
"""
FILES = {
    "LICENSE": "MIT license text",
    "README.md": README,
    "typst.toml": MANIFEST,
    "thumbnail.png": "thumbnail bytes",
    "paper-typoster.typ": '#import "src/poster.typ": *',
    "src/poster.typ": "#let poster = []",
    "template/main.typ": '#import "@preview/paper-typoster:0.2.0": *',
    "assets/preview.png": "repository asset",
    "docs/TESTING.md": "test instructions",
    "examples/poster.typ": "example",
    "tests/internal-fixture.typ": "fixture",
    "tools/wrap-table.tex": "standalone",
}


class ReadmeQuickStartTest(unittest.TestCase):
    def test_typst_quick_start_blocks_match(self):
        fence = re.compile(rb"^```typst\n(.*?)^```$", re.MULTILINE | re.DOTALL)
        english = fence.findall((ROOT / "README.md").read_bytes())
        chinese = fence.findall((ROOT / "README-zh.md").read_bytes())
        self.assertEqual(len(english), 1, "Expected one Typst quick-start block in README.md")
        self.assertEqual(chinese, english, "README-zh.md must match the Typst quick start in README.md")


class BuildUniversePackageTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="paper-typoster-package-test-")
        self.addCleanup(temporary.cleanup)
        self.workspace = pathlib.Path(temporary.name)
        self.repo = self.workspace / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.script = self.repo / "scripts" / "build-universe-package"
        self.script.parent.mkdir()
        shutil.copyfile(ROOT / "scripts" / self.script.name, self.script)
        for name, data in FILES.items():
            self.write(name, data)
        self.commit()

    def write(self, relative, text):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def git(self, *args):
        result = subprocess.run(
            ["git", "-C", str(self.repo), *args], check=True,
            capture_output=True, text=True,
        )
        return result.stdout.strip()

    def commit(self, *paths):
        self.git("add", "--", *(paths or (*FILES, "scripts/build-universe-package")))
        self.git(
            "-c", "user.name=Package Fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgSign=false", "-c", "core.hooksPath=/dev/null",
            "commit", "-qm", "test: stage package fixture",
        )

    def build(self, name="result", ref="HEAD"):
        output = self.workspace / name
        run = subprocess.run(
            ["python3", str(self.script), str(output), "--ref", ref],
            cwd=self.repo, capture_output=True, text=True,
        )
        return run, output

    def test_allowlist_and_reproducible_hash(self):
        result, output = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            {path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file()},
            {
                "LICENSE", "README.md", "typst.toml", "thumbnail.png", "paper-typoster.typ",
                "src/poster.typ", "template/main.typ",
            },
        )
        self.assertIn(f"Built @preview/paper-typoster:{VERSION} from {self.git('rev-parse', 'HEAD')}", result.stdout)
        again, _ = self.build("again")
        self.assertEqual(again.returncode, 0, again.stderr)
        hash_pattern = r"tree-sha256: ([0-9a-f]{64})"
        self.assertIsNotNone(re.search(hash_pattern, result.stdout))
        self.assertEqual(re.search(hash_pattern, result.stdout)[1], re.search(hash_pattern, again.stdout)[1])

    def test_ref_is_used_instead_of_head(self):
        first = self.git("rev-parse", "HEAD")
        self.write("LICENSE", "replacement")
        self.commit("LICENSE")
        result, output = self.build(ref=first)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((output / "LICENSE").read_text(), FILES["LICENSE"])

    def test_dirty_worktree_fails_without_output(self):
        self.write("docs/TESTING.md", "uncommitted change")
        result, output = self.build()
        self.assertEqual(result.returncode, 2)
        self.assertIn("dirty", result.stderr)
        self.assertFalse(output.exists())

    def test_existing_or_inside_repository_output_is_refused(self):
        for name in ("existing", "repo/package-output"):
            with self.subTest(name=name):
                if name == "existing":
                    (self.workspace / name).mkdir()
                result, output = self.build(name=name)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(output.exists(), name == "existing")

    def test_invalid_manifest_field_fails(self):
        self.write("typst.toml", MANIFEST.replace('compiler = "0.15.0"', 'compiler = "0.14.0"'))
        self.commit("typst.toml")
        result, output = self.build()
        self.assertEqual(result.returncode, 2)
        self.assertIn("package.compiler", result.stderr)
        self.assertFalse(output.exists())

    def test_stale_template_import_fails(self):
        self.write("template/main.typ", '#import "@preview/paper-typoster:0.1.0": *')
        self.commit("template/main.typ")
        result, output = self.build()
        self.assertEqual(result.returncode, 2)
        self.assertIn("template/main.typ", result.stderr)
        self.assertFalse(output.exists())

    def test_universe_unsafe_readme_patterns_fail(self):
        cases = (
            ("\ntypst compile --root . examples/poster.typ", "repo-only Typst command"),
            ("\ntypst eval --in examples/poster.typ 1", "repo-only Typst command"),
            ("\n[Docs](./docs/TESTING.md)", "links outside the package"),
            ("\n[Example](https://github.com/xwysyy/Paper-Typoster/blob/main/examples/poster.typ)", "commit SHA"),
            ("\n`@preview/paper-typoster:0.1.0`", "must reference only"),
        )
        for index, (extra, error) in enumerate(cases):
            with self.subTest(extra=extra):
                self.write("README.md", README + extra)
                self.commit("README.md")
                result, output = self.build(f"unsafe-{index}")
                self.assertEqual(result.returncode, 2)
                self.assertIn(error, result.stderr)
                self.assertFalse(output.exists())
