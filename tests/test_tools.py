"""Test packaging and visual tools in an isolated working tree."""
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class Tools(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_readmes(self):
        en, zh = [(ROOT / name).read_text() for name in ('README.md', 'README-zh.md')]
        for pattern, count in [(r'^```typst\n(.*?)^```$', 1), (r'https://raw\.[^)]*/theme-sunset-[a-z]+\.png', 2)]:
            blocks = re.findall(pattern, en, re.S | re.M)
            self.assertEqual(len(blocks), count)
            self.assertEqual(blocks, re.findall(pattern, zh, re.S | re.M))

    def test_package(self):
        repo = self.tmp / 'repo'
        repo.mkdir()
        for name in ['LICENSE', 'typst.toml', 'paper-typoster.typ', 'README.md', 'thumbnail.png', 'src', 'template', 'scripts']:
            path = ROOT / name
            (shutil.copytree if path.is_dir() else shutil.copy)(path, repo / name)

        def git(*args):
            return subprocess.check_output(['git', '-c', 'user.name=Fixture', '-c', 'user.email=test@example.org',
                                            '-c', 'commit.gpgSign=false', *args], cwd=repo)

        def build(name, ref='HEAD', error=None):
            dst = self.tmp / name
            p = subprocess.run(['scripts/build-universe-package', dst, '--ref', ref], cwd=repo, capture_output=True, text=True)
            self.assertEqual(p.returncode, 2 if error else 0, p.stderr)
            if error:
                self.assertIn(error, p.stderr)
                self.assertFalse(dst.exists())
            return p.stdout.split('tree-sha256: ')[-1]

        git('init', '-q')
        git('add', '.')
        git('commit', '-qm', 'start')
        first = git('rev-parse', 'HEAD').decode().strip()
        digest = build('stage')
        expected = {'LICENSE', 'README.md', 'thumbnail.png', 'paper-typoster.typ', 'typst.toml', 'src', 'template'}
        self.assertEqual({p.name for p in (self.tmp / 'stage').iterdir()}, expected)
        build('repo/output', error='outside')
        for name, extra, error in [
            ('README.md', 'typst compile examples/poster.typ', 'repo-only'),
            ('README.md', '[docs](./docs/TESTING.md)', 'outside'),
            ('README.md', '[docs](https://github.com/xwysyy/Paper-Typoster/blob/main/file)', 'commit SHA'),
            ('template/main.typ', '#import "@preview/paper-typoster:0.1.0": *', 'must reference only'),
            ('typst.toml', 'compiler="0.14.0"', 'package.compiler'),
        ]:
            git('restore', '--source', first, '--worktree', '.')
            path = repo / name
            source = path.read_text()
            path.write_text(source.replace('compiler = "0.15.0"', extra) if name == 'typst.toml' else source+'\n'+extra)
            build('dirty', error='dirty')
            git('commit', '-qam', 'change')
            build('invalid', error=error)
        self.assertEqual(build('again', first), digest)

    def test_visual_publication(self):
        publish = runpy.run_path(str(ROOT / 'scripts/render-visuals'))['publish']
        out = self.tmp / 'current'
        shutil.copytree(ROOT / 'tests/visual-baseline', out)
        sample = next(out.iterdir())
        for bad in (None, b'not a PNG', sample.read_bytes()[:-1]):
            with self.assertRaises(ValueError), publish(out) as staged:
                shutil.copytree(out, staged, dirs_exist_ok=True)
                target = staged / sample.name
                if bad is None:
                    target.unlink()
                else:
                    target.write_bytes(bad)
            self.assertEqual(sample.read_bytes(), (ROOT / 'tests/visual-baseline' / sample.name).read_bytes())
        (out / 'notes').touch()
        with self.assertRaisesRegex(ValueError, 'outside'), publish(out) as staged:
            shutil.copytree(ROOT / 'tests/visual-baseline', staged, dirs_exist_ok=True)
        self.assertTrue((out / 'notes').exists())

    def test_pixel_diff(self):
        a, b, diff = (self.tmp / name for name in ('before', 'after', 'diff'))
        for folder, alpha in ((a, 255), (b, 0)):
            folder.mkdir()
            Image.new('RGBA', (1, 1), (0, 0, 0, alpha)).save(folder / 'x.png')
        cmd = ['scripts/compare-png', a, b, '--diff-dir', diff]
        self.assertEqual(subprocess.run(cmd, cwd=ROOT, capture_output=True).returncode, 1)
        self.assertEqual(Image.open(diff / 'x.png').getpixel((0, 0)), (255, 0, 0, 255))
        subprocess.check_call([*cmd, '--threshold', '1'], cwd=ROOT)
