"""Readable report on real catalog answers from disposable profiles. Synthetic only, no network.

python3 -B test_history_report.py OLD_KIT NEW_KIT
"""
import copy, hashlib, json, re, subprocess, sys, tempfile, unittest
from html.parser import HTMLParser
from pathlib import Path
import history_report as h
import test_history_catalog as t   # reads the two kit paths from argv

c = h.c
SCRIPT = Path(h.__file__).resolve()
OLD, NEW, SAME = (f'{sha}={path}' for sha, path in ((t.OLD, t.OLD_PATH), (t.NEW, t.NEW_PATH), (t.SAME, t.NEW_PATH)))
LABEL = {'plan': 'Проверенный план', 'result': 'Проверенный результат', 'refusal': 'Проверенный отказ',
         'ambiguous': 'Неоднозначно', 'unconfirmed': 'Неизвестно'}
EVIL = '<img src=x onerror=alert(1)>"\'&\u202e\x00'


class Page(HTMLParser):
    """Read the page back independently of the renderer."""
    def __init__(self, html):
        super().__init__()
        self.tags, self.attrs, self.rows, self.numbers, self.words = [], [], [], [], []
        self.cell = self.number = None
        self.feed(html)
        self.close()
        self.text = ' '.join(' '.join(self.words).split())

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs += attrs
        if tag == 'tr':
            self.rows.append([])
        if tag in ('td', 'th'):
            self.cell = []
        self.number = tag == 'dd'

    def handle_endtag(self, tag):
        if tag in ('td', 'th'):
            self.rows[-1].append(' '.join(self.cell))
            self.cell = None

    def handle_data(self, data):
        if self.tags[-1:] != ['style']:
            self.words.append(data)
        if self.cell is not None and data.strip():
            self.cell.append(data.strip())
        if self.number and data.strip():
            self.numbers.append(int(data))


def raw(out):
    return json.dumps(out, ensure_ascii=False).encode()


class Report(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        root = Path(tmp.name)
        cls.home, cls.empty, cls.ops, kits = root / 'профиль', root / 'пусто', {}, {}
        cls.empty.mkdir()
        for spec in (OLD, NEW):     # run only verified bytes, never the supplied directory
            sha, data = c.load_kit(spec)
            kits[spec] = root / sha
            for name, body in data.items():
                (kits[spec] / name).parent.mkdir(parents=True, exist_ok=True)
                (kits[spec] / name).write_bytes(body)
        for spec, op in ((OLD, 'plan'), (NEW, 'plan'), (NEW, 'result'), (NEW, 'quote'), (NEW, 'conflict'),
                         (NEW, 'quote-bad'), (NEW, 'legacy-damaged')):
            name = subprocess.run([sys.executable, '-I', '-B', '-c', t.MAKE, str(kits[spec]), str(cls.home), op],
                                  capture_output=True, text=True, check=True).stdout.strip()
            cls.ops[name] = (spec, op)
        catalog = [sys.executable, '-I', '-B', str(Path(c.__file__).resolve())]
        homes = dict(both=['--closed', cls.home, OLD, NEW], twins=['--closed', cls.home, NEW, SAME],
                     nokit=['--closed', cls.home, 'my-secret-path'], empty=['--closed', cls.empty, NEW],
                     refused=[cls.home, NEW], missing=['--closed', root / 'нет такой', NEW])
        jobs = {k: subprocess.Popen(catalog + list(map(str, a)), stdout=subprocess.PIPE) for k, a in homes.items()}
        cls.raw = {k: p.communicate()[0] for k, p in jobs.items()}
        # Unrelated objects are added only after the clean observations.
        (cls.home / 'sessions' / 'SECRETNAME').mkdir()
        cls.raw['foreign'] = subprocess.run(catalog + ['--closed', str(cls.home), NEW], stdout=subprocess.PIPE).stdout
        cls.out = json.loads(cls.raw['both'])

    def good(self, data):
        code, html = h.render(data)
        page = Page(html)
        self.assertEqual(code, 0, page.text)
        out = json.loads(data)
        counts = out['accounting']['verification']
        self.assertEqual(page.numbers, [counts[k] for k in LABEL])
        self.assertEqual(sum(page.numbers), len(out['episodes']))
        rows = page.rows[1:]
        self.assertEqual([r[0] for r in rows], [e['id'] for e in out['episodes']])
        for row, e in zip(rows, out['episodes']):
            shas = [k['sha'] for k in e['kits'] if k['state'] in h.FITS]
            self.assertEqual(row[3].split(), shas or ['нет'])
        self.assertIn(out['accounting']['status'].lower(), page.text.lower())
        self.assertIn('Полнота не доказывается', page.text)
        self.assertIn(hashlib.sha256(data).hexdigest(), page.text)
        return page, dict((r[0], r) for r in rows)

    def bad(self, data, reason=''):
        code, html = h.render(data)
        page = Page(html)
        self.assertEqual(code, 2, page.text)
        self.assertIn('Отчёт не составлен', page.text)
        self.assertIn(reason, page.text)
        self.assertEqual((page.numbers, page.rows), ([], []))
        self.assertIsNone(re.search(r'[0-9]{8}-[0-9]{6}-', html))
        return page

    def test_statuses_follow_what_was_made(self):
        page, rows = self.good(self.raw['both'])
        self.assertEqual(page.numbers, [2, 1, 2, 0, 2])
        want = {'plan': 'plan', 'result': 'result', 'quote': 'refusal', 'conflict': 'refusal'}
        for name, (spec, op) in self.ops.items():
            with self.subTest(op=op):
                kind = want.get(op, 'unconfirmed')
                self.assertTrue(rows[name][1].startswith(LABEL[kind]), rows[name])
                self.assertEqual(rows[name][3], spec.split('=')[0] if op in want else 'нет')
                if kind == 'refusal':
                    self.assertNotIn('сделки не было', rows[name][1])
                    self.assertIn('Наличие входа или остатка этим не устанавливается', rows[name][1])
                    if op == 'conflict':
                        self.assertIn('остаток позиции возможен', rows[name][2])
                    self.assertIn({'quote': 'QuoteMismatch', 'conflict': 'TapeConflict'}[op], rows[name][2])
        self.assertIn('под вопросом', page.text)

    def test_ambiguous_lists_every_sha_and_chooses_none(self):
        page, rows = self.good(self.raw['twins'])
        self.assertEqual(page.numbers, [0, 0, 0, 4, 3])
        for name, (spec, op) in self.ops.items():
            if spec == NEW and op in ('plan', 'result', 'quote', 'conflict'):
                self.assertEqual(rows[name][3].split(), [t.NEW, t.SAME])
                self.assertTrue(rows[name][1].startswith('Неоднозначно'))
                if op == 'conflict':
                    self.assertIn('остаток позиции возможен', rows[name][2])


    def test_whole_folder_is_not_a_result(self):
        page, rows = self.good(self.raw['nokit'])
        self.assertEqual(page.numbers, [0, 0, 0, 0, 7])
        name = next(n for n, (_, op) in self.ops.items() if op == 'result')
        self.assertIn('целая, но это не подтверждение', rows[name][2])
        self.assertNotRegex(' '.join(rows[name]).lower(), 'результат|result')
        self.assertNotIn('my-secret-path', page.text)       # a mistyped kit argument may be a private path

    def test_foreign_objects_and_empty(self):
        page, _ = self.good(self.raw['foreign'])
        self.assertIn('посторонние', page.text)
        self.assertNotIn('SECRET', page.text)
        page, rows = self.good(self.raw['empty'])
        self.assertEqual((page.numbers, rows), ([0] * 5, {}))
        self.assertIn('не доказывает, что попыток не было', page.text)

    def test_catalog_refusal(self):
        self.bad(self.raw['refused'], 'Требуется --closed')
        self.bad(self.raw['missing'], 'Каталог сам ответил отказом')
        out = json.loads(self.raw['refused'])
        self.bad(raw(dict(out, episodes=self.out['episodes'])), 'противоречит сам себе')
        self.bad(raw(dict(out, accounting=self.out['accounting'])), 'противоречит сам себе')
        self.bad(raw(dict(self.out, error='x')), 'противоречит сам себе')

    def test_broken_bytes(self):
        good = self.raw['both']
        for data in (b'', good[:-9], good + good, good.decode().encode('utf-16'), b'\xff' + good, b'[]', b'null',
                     b'[' * 200000, good.replace(b'"writes": 0', b'"writes": NaN', 1),
                     good.replace(b'"writes": 0', b'"writes": 1, "writes": 0', 1), b' ' * (h.MAX_JSON + 1)):
            with self.subTest(data=data[:20], size=len(data)):
                self.bad(data)

    def test_any_missing_or_extra_field(self):
        def walk(node, path=()):
            if isinstance(node, dict):
                yield path
                for k, v in node.items():
                    yield from walk(v, path + (k,))
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    yield from walk(v, path + (i,))
        places = list(walk(self.out))
        self.assertGreater(len(places), 30)
        statuses = [r[1] for r in Page(h.render(raw(self.out))[1]).rows]
        for path in places:
            def at(out):
                for k in path:
                    out = out[k]
                return out
            for key in at(self.out):
                out = copy.deepcopy(self.out)
                del at(out)[key]
                self.bad(raw(out))
                for wrong in ([], {}, 'x', 1.5, -1, True if at(self.out)[key] is not True else False):
                    out = copy.deepcopy(self.out)
                    at(out)[key] = wrong
                    if key in ('reason', 'detail') or (key == 'refusal' and wrong == 'x') or (
                            key == 'registration' and type(wrong) is bool):
                        # Free text, or a hint that decides nothing for damaged and special
                        # records: never a crash, and an accepted page keeps every status.
                        code, html = h.render(raw(out))
                        if code == 0:
                            self.assertEqual([r[1] for r in Page(html).rows], statuses)
                    else:
                        with self.subTest(path=path, key=key, wrong=wrong):
                            self.bad(raw(out))
            out = copy.deepcopy(self.out)
            at(out)['pnl'] = 5
            self.bad(raw(out))

    def test_lies(self):
        def change(reason, edit, source='both'):
            out = json.loads(self.raw[source])
            edit(out, out['episodes'], out['accounting'])
            with self.subTest(reason=reason):
                self.bad(raw(out), reason)
        pick = {op: n for n, (spec, op) in self.ops.items() if spec == NEW}
        def row(rows, op):
            return next(r for r in rows if r['id'] == pick[op])
        def swap(out, rows, acc):       # the sum stays right
            acc['verification'].update(plan=1, result=2)
        def duplicate(out, rows, acc):  # even with matching totals
            rows.append(copy.deepcopy(row(rows, 'plan')))
            acc['episodes'] += 1
            acc['verification']['plan'] += 1
        def promote(out, rows, acc):    # a damaged record called a result, counters adjusted
            r = row(rows, 'legacy-damaged')
            r['kits'][1]['state'], r['fit'], r['why'] = 'проверенный результат', t.NEW, None
            acc['verification']['unconfirmed'] -= 1
            acc['verification']['result'] += 1
        change('Счётчики не совпадают', swap)
        change('Счётчики не совпадают', lambda o, r, a: a.update(episodes=8))
        change('Один ID', duplicate)
        change('не следует из его ответа', promote)
        change('Выбранный SHA', lambda o, r, a: row(r, 'plan').update(fit=None))
        change('Выбранный SHA', lambda o, r, a: row(r, 'plan').update(fit=t.NEW), 'twins')
        change('Пояснение', lambda o, r, a: row(r, 'quote-bad').update(why=None))
        change('Статус отказа', lambda o, r, a: row(r, 'quote-bad').update(record='проверенный отказ'))
        change('повторный SHA', lambda o, r, a: row(r, 'plan')['kits'].append(row(r, 'plan')['kits'][0]))
        change('не следует из его ответа', lambda o, r, a: row(r, 'plan')['kits'][1]['raw'].update(future=1))
        change('Статус учёта', lambda o, r, a: a.update(status='расхождений не видно', reasons=[]))
        change('Статус учёта', lambda o, r, a: a.update(status='расхождений не видно', reasons=[]), 'foreign')
        change('Раздел не согласуется', lambda o, r, a: [s.update(ids=0) for s in a['sections'].values()])
        change('закрытый неизменный', lambda o, r, a: o.update(observed_same=None))
        change('недопустимым ID', lambda o, r, a: r[0].update(id=EVIL))
        change('незнакомый', lambda o, r, a: row(r, 'plan')['kits'][1].update(sha=EVIL))

    def test_quiet_status_needs_quiet_facts(self):
        out = copy.deepcopy(self.out)
        keep = {n for n, (_, op) in self.ops.items() if op in ('plan', 'result', 'quote', 'conflict')}
        out['episodes'] = [r for r in out['episodes'] if r['id'] in keep]
        acc = out['accounting']
        acc.update(status='расхождений не видно', reasons=[], episodes=5)
        acc['verification']['unconfirmed'] = 0
        for s in acc['sections'].values():
            s['ids'] = min(s['ids'], 5)
        self.good(raw(out))
        for edit in (lambda: acc.update(other_in_root=1), lambda: acc['sections']['sessions'].update(other=1),
                     lambda: acc['sections']['disclosures'].update(state='есть', ids=0),
                     lambda: acc['sections']['disclosures'].update(state='не папка', ids=0)):
            saved = copy.deepcopy(acc)
            edit()
            self.bad(raw(out), 'Статус учёта')
            acc.clear()
            acc.update(saved)

    def test_pair_sections_are_required_by_actual_catalog_row(self):
        plan = next(r for r in self.out['episodes'] if r['record'] == 'целая'
                    and r['detail'] == 'plan' and r['fit'])
        for missing in ('sessions', 'receipts'):
            with self.subTest(missing=missing):
                out = copy.deepcopy(self.out)
                out['episodes'] = [copy.deepcopy(plan)]
                acc = out['accounting']
                acc.update(status='расхождений не видно', reasons=[], episodes=1, other_in_root=0,
                           verification=dict(plan=1, result=0, refusal=0, ambiguous=0, unconfirmed=0))
                for section in acc['sections']:
                    acc['sections'][section] = dict(state='нет' if section in (missing, 'disclosures') else 'есть',
                                                    ids=0 if section in (missing, 'disclosures') else 1, other=0, system=0)
                self.bad(raw(out), 'Раздел не согласуется')
        # Still impossible with the directories present: there must be at least
        # as many distinct objects in each as confirmed structural pairs.
        out = copy.deepcopy(self.out)
        out['accounting']['sections']['sessions']['ids'] = 0
        self.bad(raw(out), 'Раздел не согласуется')

    def test_training_context_not_market_evidence(self):
        page, _ = self.good(self.raw['both'])
        self.assertIn('Учебный контур Разведчика', page.text)
        self.assertIn('рыночные наблюдения и сделки не подтверждены', page.text)

    def test_injection_is_visible_text(self):
        clean = Page(h.render(self.raw['both'])[1]).tags
        out = copy.deepcopy(self.out)
        for r in out['episodes']:
            if r['record'] == 'повреждённая':
                r['detail'] = EVIL
            for k in r['kits']:
                if k['raw']['refusal'] and k['raw']['refusal'] != 'TapeConflict':
                    k['raw']['refusal'] = EVIL
                k['raw']['reason'] = EVIL
        out['accounting']['reasons'] = [EVIL] * len(out['accounting']['reasons'])
        page, _ = self.good(raw(out))
        self.assertEqual(page.tags, clean)
        self.assertGreater(page.text.count('<img src=x onerror=alert(1)>"\'&\\u202e\\u0000'), 8)
        # A lone surrogate reaches the catalog JSON as a backslash escape.
        refusal = json.dumps(dict(unchanged=False, observed_same=None, episodes=[], error=EVIL + '\ud800')).encode()
        page = self.bad(refusal, '\\u202e\\u0000\\ud800')
        self.assertNotIn('img', page.tags)

    def test_page_is_static(self):
        for data in self.raw.values():
            page = Page(h.render(data)[1])
            self.assertFalse(set(page.tags) & {'script', 'img', 'link', 'iframe', 'form', 'object', 'svg', 'base'})
            for name, value in page.attrs:
                self.assertFalse(name.startswith('on') or name in ('src', 'style'), name)
                if name == 'href':
                    self.assertEqual(value, '#list')
            self.assertNotRegex(h.render(data)[1], r'url\(|@import|https?:')

    def test_cli_touches_nothing(self):
        """A process-wide audit: no write, network, child process or profile path."""
        watch = ('import sys, runpy, os\nui, script = sys.argv[1:]\n'
                 'ok = tuple(os.path.realpath(p) for p in (sys.prefix, sys.base_prefix, ui))\n'
                 'def guard(e, a):\n'
                 '    if e == "open" and not isinstance(a[0], int):\n'
                 '        wr = (a[2] or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)\n'
                 '        if wr or not os.path.realpath(os.fsdecode(a[0])).startswith(ok): os._exit(77)\n'
                 '    if e.startswith(("socket.", "subprocess.", "os.system", "os.exec", "os.fork", "os.posix_spawn",'
                 ' "os.mkdir", "os.remove", "os.rename", "tempfile.", "shutil.")): os._exit(78)\n'
                 'sys.addaudithook(guard)\nsys.argv = [script]\nrunpy.run_path(script, run_name="__main__")\n')
        before = c.tree(self.home, True)
        for name, data in self.raw.items():
            with self.subTest(name=name):
                done = subprocess.run([sys.executable, '-I', '-B', '-c', watch, str(SCRIPT.parent), str(SCRIPT)],
                                      input=data, capture_output=True, env={'PYTHONIOENCODING': 'cp1252'})
                code, html = h.render(data)
                self.assertEqual((done.returncode, done.stdout.decode()), (code, html), done.stderr)
        self.assertEqual(c.tree(self.home, True), before)
        done = subprocess.run([sys.executable, '-I', '-B', str(SCRIPT), str(self.home)], input=b'', capture_output=True)
        self.assertEqual(done.returncode, 2)
        self.assertNotIn(str(self.home), done.stdout.decode())


if __name__ == '__main__':
    unittest.main(verbosity=2)
