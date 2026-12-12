"""Run the checker against measured posters and mutations of those measurements."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_posters import ROOT, IMPORT, GRID, poster, query


class Checker(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = self.tmp / 'poster.typ'
        package = self.tmp / 'preview/paper-typoster/0.2.0'
        package.parent.mkdir(parents=True)
        package.symlink_to(ROOT, target_is_directory=True)

    def check(self, data, *flags, status=0):
        if isinstance(data, str):
            self.source.write_text('#import "@preview/paper-typoster:0.2.0": *\n' + data)
            cmd = ['scripts/poster-check', self.source, '--package-path', self.tmp, '--ppi', '72']
        else:
            cmd = ['scripts/poster-check.py', '-']
        result = subprocess.run([*cmd, '--format', 'json', *flags], cwd=ROOT,
                                input=json.dumps(data), capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        report = json.loads(result.stdout)
        if status == 2:
            return report['error']
        return {d['type']: d for d in report['diagnostics']}

    def sample(self, heights=(560, 560, 560)):
        body = '#poster-grid(..' + str(heights) + '.map(h => poster-section[Test][#rect(height:h*1pt)]))'
        return query(poster('style:"classic", title:[Study]', body, 'paper:(width:1000pt,height:1000pt)'))

    def test_profiles_and_rules(self):
        data = self.sample()
        count = ('--page-count', '1')
        self.assertFalse(self.check(data, *count))
        self.assertIn('telemetry_missing', self.check([], status=1))
        self.assertIn('page_count_unknown', self.check(data))
        self.assertIn('page_count_mismatch', self.check(data, '--page-count', '2', status=1))
        rules = self.tmp / 'rules.toml'
        for key, status in [('expected_count', 1), ('expected_cout', 2)]:
            rules.write_text(f'[page]\n{key}=2')
            self.check(data, *count, '--rules', rules, status=status)
        data[0]['style_overridden'] = True
        for flags, level, status in [([], 'warning', 0), (['--strict'], 'warning', 1),
                                     (['--profile','agent'], 'error', 1), (['--profile','agent','--advisory'], 'error', 0)]:
            hit = self.check(data, *count, *flags, status=status)['style_override_used']
            self.assertEqual((hit['severity'], hit['action']), (level, 'restore_preset_style'))

    def test_fit_and_balance(self):
        data = self.sample((560, 80, 560))
        for profile, level, code in [('human', 'warning', 0), ('agent', 'error', 1)]:
            issues = self.check(data, '--page-count', '1', '--profile', profile, status=code)
            self.assertEqual(issues['column_imbalance']['severity'], level)
        issues = self.check(self.sample((400, 250, 400)), '--page-count', '1')
        self.assertEqual(issues.keys(), {'low_fill_ratio', 'column_shortfall_warn', 'column_range_warn'})
        page, title, layout, first, second, _ = data = self.sample()
        layout['columns'][0]['natural_height_pt'] += 40
        layout['fit']['state'] = 'compressed'
        hits = self.check(data, '--page-count', '1', status=1)
        self.assertEqual(hits.keys(), {'flow_compression'})
        self.assertAlmostEqual(hits['flow_compression']['details']['compression_pt'], 40)
        layout['fit']['page_overflow_ratio'] = 0.1
        first['overflow_x'], second['body_height_pt'] = True, 0.01
        issues = self.check(data, status=1)
        self.assertEqual(issues['invalid_fit_state']['action'], 'report_bug')
        self.assertEqual(issues['empty_section']['action'], 'add_content')
        self.assertEqual(issues['section_overflow_x']['action'], 'trim_or_wrap_wide_content')

    def test_bad_records(self):
        data = self.sample()
        for i, key, values in [
            (2, 'schema', ['v999']), (0, 'page_height_pt', [float('inf'), True]), (0, 'style', ['tinted']),
            (0, 'title_style', ['clean']), (0, 'header_style', ['plain']), (1, 'title_style', ['open']),
            (1, 'height_pt', [-1]), (2, 'splits', [[0,2,1,3], [0,1,1,3], [0,1,2,4]]),
            (2, 'fit', [{'state':'tight'}]),
        ]:
            for value in values:
                with self.subTest(field=key, value=value):
                    broken = [*data[:i], dict(data[i], **{key:value}), *data[i+1:]]
                    self.assertIn(key, self.check(broken, '--advisory', status=2))
        for bottom in (None, 1, 500):
            data[1].update(title_style='tinted', tint_bottom_pt=bottom)
            self.assertIn('tint_bottom_pt', self.check(data, status=2))
        del data[0]['has_footer']
        self.assertIn('has_footer', self.check(data, status=2))

    def test_repeated_ids(self):
        data = query(poster(body='''
          #poster-grid(columns:2, poster-section[A][Body], [No section record])
          #poster-section[Standalone][Outside]
          #poster-grid(columns:2, poster-section[B][Body], pad(x:6pt,poster-section[C][Body]))
        ''', size='paper:(width:640pt,height:680pt)'))
        hit = self.check(data, '--page-count', '1', status=1)['telemetry_missing']
        self.assertEqual(hit['details']['actual_by_column'], [1, 0])
        self.assertEqual(hit['details']['grid_origin_pt'], data[1]['grid_origin_pt'])

    def test_expected_panics(self):
        for code, error in [
            ('poster-grid(balance:"average",[X])', 'balance'), ('poster-grid(columns:(1fr,0fr),[X])','columns'),
            ('poster-grid(gutter:-1pt,[X])','nonnegative'), ('poster-grid(section-gap:-1pt,[X])','nonnegative'),
            ('poster-section([A],[B],header-style:"bad")','header-style'), ('poster-section[A][]','body'),
            ('stat-strip(metric([42],none))','label'), ('textbox()','at least one body'),
            ('textbox(width:10pt,gutter:10pt,[A],[B])','no space'),
            ('show: paper-typoster.with(style:"minimal")','style'), ('show: paper-typoster.with(title-style:"bar")','title-style'),
            ('show: paper-typoster.with(theme:"other")','unknown Paper-Typoster theme'),
            ('show: paper-typoster.with(theme:(sea:black,sky:black,skyll:white,paper:white))','page-fill'),
            *((f'show: paper-typoster.with(theme:themes.sky + ({field}))','requires a color')
              for field in ['page-fill:none','page-fill:auto','paper:42']),
        ]:
            with self.subTest(code=code):
                result = subprocess.run(['typst','compile','--root',ROOT,'--diagnostic-format','short','-','-'],
                                        input=IMPORT + '#' + code + '\nPoster', text=True,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, cwd=ROOT)
                self.assertEqual(result.returncode, 1)
                self.assertRegex(result.stderr, 'panicked with: .*' + error)

    def test_alternative_split(self):
        # Moving B to the narrow column improves balance but costs about 20 pt.
        body = '''#poster-grid(columns:(1fr,1.2fr), section-gap:0pt,
          poster-section[A][#rect(height:415pt)],
          poster-section[B][#layout(s => rect(height: if s.width < 400pt { 136pt } else { 16pt }))],
          poster-section[C][#rect(height:515pt)])'''
        for height in (1000, 784):
            data = query(poster(body=body, size=f'paper:(width:1000pt,height:{height}pt)'))
            hits = self.check(data, '--page-count', '1')
            self.assertEqual(data[1]['splits'], [0, 1, 3])
            self.assertEqual('alternative_split_available' in hits, height == 1000)
            if height == 1000:
                self.assertEqual(hits['alternative_split_available']['details']['splits'], [0, 2, 3])

    def test_ink_and_overflow(self):
        mark = '#place(top+left,dx:100%+2pt,dy:16pt,rect(width:4pt,height:22pt,fill:black))'
        edge = '#place(top+right,dx:34pt,rect(width:16pt,height:8pt,fill:black))'
        stray = '#place(top+left,dy:400pt,rect(width:40pt,height:20pt,fill:black))'
        overhang = '#block(height:60pt,[Body #place(bottom+left,dy:10pt,rect(height:2pt,fill:black))])'
        for body, expected in [
            ('#metadata((count:4,)) <custom>\n' + GRID + '\n#poster-section[More][Text]', None),
            (GRID.replace('Four samples.', overhang), None),
            ('#poster-title[Drift]\n' + GRID, None),
            ('#poster-title[Drift]\n' + GRID.replace('Four', edge + ' Four'), 'edge_ink'),
            ('#poster-title[ExtraordinaryUnbreakableWord]\n' + GRID, 'title_overflow'),
            ('#poster-title([A],left-logo:rect(width:520pt))\n' + GRID, 'title_overflow'),
            ('#poster-title([A],right-logo:rect(height:190pt))\n' + GRID, 'title_overflow'),
            (stray + '\n' + GRID, 'render_telemetry_mismatch'),
            (GRID.replace('Four', '#rect(height:590pt) Four'), 'page_overflow'),
            (f'#poster-grid(columns:2,gutter:8pt,poster-section[A][{mark} Left],poster-section[B][Right])', 'gutter_ink'),
        ]:
            with self.subTest(body=body):
                hits = self.check(poster(body=body), '--profile', 'agent', status=int(bool(expected)))
                if expected:
                    self.assertEqual(hits[expected]['severity'], 'error')

    def test_cards(self):
        for color in ('#33669966', '#113355'):
            source = poster(f'theme:themes.sky + (skyll:rgb("{color}"),)', '''
              #poster-grid(columns:1, poster-section[Hollow][#textbox(radius:2em)[#block(height:74pt)]],
                poster-section[Solid][#textbox(radius:2em)[#red[Real ink]]])
            ''')
            findings = self.check(source, '--pixels')
            self.assertEqual(findings['hollow_section']['severity'], 'warning')
            self.assertEqual(findings['hollow_section']['details']['title'], 'Hollow')
        for columns, expected in [('2', 1), ('(1fr,5fr)', 0)]:
            source = poster(body=f'''#poster-grid(columns:{columns},poster-section[Set][Data.],
              poster-section[Types][#textbox([P\n\n#grid(columns:(46pt,42pt),[Format],[Budget])],[No])])''',
                            size='paper:(width:480pt,height:480pt)')
            hits = self.check(source, '--profile','agent',status=expected)
            if expected:
                card = hits['card_overflow_x']['details']
                self.assertEqual((card['component'], card['card_index']), ('textbox', 1))
