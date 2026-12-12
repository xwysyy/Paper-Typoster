"""Exercise the package through real Typst output, including its v2 metadata."""
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import subprocess
import unittest
import xml.etree.ElementTree as ET
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IMPORT = '#import "/paper-typoster.typ": *\n'
FONTS = 'font:"Libertinus Serif", heading-font:"Libertinus Serif", code-font:"DejaVu Sans Mono"'
GRID = '#poster-grid(columns:1, poster-section[Sampling pyg][Four samples.])'


def poster(options='', body=GRID, size='paper:(width:600pt, height:540pt)'):
    return f'#show: paper-typoster.with({size}, {FONTS}, {options})\n{body}'


def typst(source, *args):
    return subprocess.check_output(['typst', *args, '--root', ROOT, '--ignore-system-fonts'],
                                   input=(IMPORT + source).encode(), cwd=ROOT)


def query(source, expr='query(metadata).map(m => m.value)'):
    return json.loads(typst(source, 'eval', '--in', '-', '--format', 'json', expr))


def raster(source):
    return Image.open(BytesIO(typst(source, 'compile', '--ppi', '72', '--format', 'png', '-', '-')))


class Layout(unittest.TestCase):
    def test_partition(self):
        # The taller 9/4/4 split beats 2/7/8 on range only when it fits.
        splits = query('', '''{
          import "/src/poster.typ": _partition
          let h = ((1pt, 1pt, 7pt, 4pt, 4pt),) * 3
          (_partition(h, 0pt, 9pt, "min-max"), _partition(h, 0pt, 9pt, "min-range"),
           _partition(h, 0pt, 7pt, "min-range"))
        }''')
        self.assertEqual(splits, [[0, 2, 3, 5], [0, 3, 4, 5], [0, 2, 3, 5]])

    def test_presets_and_overrides(self):
        for options, title, header in [
            ('', 'tinted', 'open'), ('style:"classic"', 'plain', 'bar'),
            ('title-style:"plain"', 'plain', 'open'), ('header-style:"bar"', 'tinted', 'bar'),
            ('style:"classic",title-style:"tinted"', 'tinted', 'bar'),
            ('style:"classic",header-style:"open"', 'plain', 'open'),
        ]:
            page, band, _, section = query(poster('title:[Study], ' + options))
            self.assertEqual((page['title_style'], page['header_style']), (title, header))
            self.assertEqual((band['title_style'], section['header_style']), (title, header))
            self.assertEqual(band['tint_bottom_pt'] is None, title == 'plain')
            self.assertFalse(page['style_overridden'])

    def test_sizes_bands_and_unequal_columns(self):
        page, layout, *sections = query(poster('theme:themes.sky + (sea:navy,), footer-center:[Footer]', '''
          #poster-grid(columns:(1fr,1.35fr,1fr), balance:"min-range", top:poster-banner[A],
            bottom:poster-banner[B], poster-section([One],[Body], header-style:"bar"),
            ..(34,84,53,127,67).map(n => poster-section[Other][#lorem(n)]))
        ''', 'size:"a0"'))
        self.assertAlmostEqual(page['page_width_pt'], 841 * 72 / 25.4)
        self.assertEqual([s['header_style'] for s in sections], ['bar'] + ['open'] * 5)
        self.assertEqual((layout['top_band_page'], layout['bottom_band_page']), (1, 1))
        left, middle, right = layout['col_widths_pt']
        self.assertEqual(left, right)
        self.assertAlmostEqual(middle / left, 1.35)

    def test_title(self):
        for word in ('ExtraordinaryUnbreakableWord', 'everyday word'):
            band = query(poster(f'title:[An {word}]'))[1]
            self.assertEqual(band['overflow_x'], ' ' not in word)
        for margins in ('auto', '60pt', '(left:11%,right:83pt,top:52pt,bottom:46pt)'):
            source = poster(f'title:[Study], margin:{margins}')
            _, band, grid, _ = query(source)
            _, plain, other, _ = query(source.replace('title:', 'title-style:"plain",title:'))
            self.assertEqual(band['height_pt'], plain['height_pt'])
            self.assertEqual(grid['grid_origin_pt'], other['grid_origin_pt'])
            image = raster(source).convert('RGB')
            end = int(band['tint_bottom_pt'])
            for x in (0, image.width - 1):
                red = [image.getpixel((x, y))[0] for y in (0, end // 2, end - 2, end + 1)]
                self.assertTrue(red[0] < red[1] < red[2] < red[3] == 255, red)

    def test_rule_clears_descenders(self):
        image = raster(poster()).convert('RGB')
        ink = []
        for y in range(image.height):
            rgb = image.crop((0, y, image.width, y + 1)).tobytes()
            row = bytes(b - r > 22 and r < 210 for r, b in zip(rgb[::3], rgb[2::3]))
            if bytes([1]) * (image.width // 5) in row:
                self.assertGreaterEqual(y - ink[-1], 3)
                return
            if any(row):
                ink.append(y)
        self.fail("missing open header rule")

    def test_physical_slots(self):
        for lang, direction in [('ar','auto'), ('ar','ltr'), ('en','rtl')]:
            source = f'#set text(dir:{direction})\n' + '''
              #let mark(name) = box(width:40pt, height:15pt, context [
                #metadata((name, here().position().x.pt(), text.lang, repr(text.dir))) <probe>
              ])
            ''' + poster(f'lang:"{lang}",title:mark("title"),left-logo:mark("L"),right-logo:mark("R"),'
                         'footer-left:mark("LF"),footer-right:mark("RF")')
            slots = query(source, 'query(<probe>).map(m => m.value)')
            self.assertEqual(len(slots), 5)
            for name, x, language, writing in slots:
                self.assertEqual((language, writing), (lang, direction))
                if name != 'title':
                    self.assertTrue(x < 150 if name.startswith('L') else x > 450, (name, x))

    def test_arrows_and_raw_code(self):
        for font in ('mono', '(name:mono)'):
            source = f'''#let mono = "DejaVu Sans Mono"
            #show: paper-typoster.with(font:{font}, code-font:{font}, heading-font:mono)
            #let ops = "<= -> => --> <-- <==> |->"
            #poster-grid(columns:1, poster-section[Test][
              #text(fill:rgb("#123456"))[<= -> => --> \\<-- <==> |->]
              #text(fill:rgb("#234567"), raw(ops))
              #text(fill:rgb("#345678"), raw(ops, block:true))
              #context {{
                let control = "AB CD EF GHI JKL MNOP QRS"
                assert(calc.abs(measure(raw(ops)).width - measure(raw(control)).width) < 0.01pt)
                let height(s) = measure(raw(s, block:true), width:300pt).height
                assert(calc.abs(height(ops) - height(control)) < 0.01pt)
              }}
            ])'''
            svg = ET.fromstring(typst(source, 'compile', '--format', 'svg', '-', '-'))
            glyphs = Counter(tag.get('fill') for tag in svg.iterfind('.//{*}use'))
            self.assertEqual([glyphs[c] for c in ('#123456', '#234567', '#345678')], [7, 19, 19])
