import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'ui_lint.py')
FX = os.path.join(HERE, 'fixtures', 'ui_lint')
RULES = ['U%02d' % i for i in range(1, 18)]


def lint(*parts, extra=()):
    p = subprocess.run([sys.executable, SCRIPT, '--json', *extra, *[os.path.join(FX, x) for x in parts]],
                       capture_output=True, text=True)
    try:
        data = json.loads(p.stdout)
    except ValueError:
        data = None
    return p.returncode, data, p.stdout


class UiLintTest(unittest.TestCase):
    def test_bad_hits_every_rule(self):
        code, data, _ = lint('bad')
        self.assertEqual(code, 1)
        hit = {f['rule'] for f in data['findings']}
        self.assertEqual(sorted(set(RULES) - hit), [])

    def test_good_has_zero_findings(self):
        code, data, _ = lint('good')
        self.assertEqual(code, 0)
        self.assertEqual(data['findings'], [])

    def test_allow_comment_needs_reason(self):
        code, data, _ = lint('allow')
        lines = sorted(f['line'] for f in data['findings'])
        self.assertEqual(lines, [5, 6])  # 第 5 行理由为空，第 6 行无豁免

    def test_u02_downgrades_without_viewport(self):
        code, data, _ = lint('noviewport')
        self.assertEqual(code, 0)
        self.assertEqual([(f['rule'], f['severity']) for f in data['findings']], [('U02', 'W')])

    def test_u07_off_for_tailwind_v4(self):
        _, data, _ = lint('tw4')
        self.assertEqual(data['findings'], [])

    def test_text_format_line(self):
        p = subprocess.run([sys.executable, SCRIPT, os.path.join(FX, 'bad', 'bad.css')], capture_output=True, text=True)
        first = p.stdout.splitlines()[0]
        self.assertRegex(first, r'^[EW] U\d\d \S+:\d+  .+。.+')
        self.assertRegex(p.stdout.splitlines()[-1], r'^汇总: E=\d+ W=\d+')

    def test_not_auditable(self):
        p = subprocess.run([sys.executable, SCRIPT, os.path.join(FX, 'missing')], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn('NOT AUDITABLE', p.stdout)

    def test_selftest(self):
        p = subprocess.run([sys.executable, SCRIPT, '--selftest'], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)


RENDER = os.path.join(HERE, '..', 'scripts', 'ui_render_check.mjs')
RFX = os.path.join(HERE, 'fixtures', 'render')


def render(name):
    p = subprocess.run(['node', RENDER, '--json', '--viewports', '390x844', os.path.join(RFX, name)],
                       capture_output=True, text=True)
    if p.returncode == 2:
        return None
    return {f['rule'] for f in json.loads(p.stdout)['findings']}


class RenderCheckTest(unittest.TestCase):
    def test_bad_hits_subtitle_rule(self):
        hit = render('bad.html')
        if hit is None:
            self.skipTest('缺 playwright')
        self.assertIn('R09', hit)

    def test_good_has_no_copy_findings(self):
        hit = render('good.html')
        if hit is None:
            self.skipTest('缺 playwright')
        self.assertFalse(hit & {'R09', 'R10'})


if __name__ == '__main__':
    unittest.main()
