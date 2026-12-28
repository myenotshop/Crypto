"""python3 -B -m unittest -v test_training_choice

Synthetic data only, HOME is a temporary folder. The learner's paper choice before reveal (training_choice.py)
on top of the unchanged training_start.py and engine. The window runs on fake_tk (Linux, no display): not real Tk.
"""
import json, os, shutil, sys, tempfile, unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fake_tk
import training_start as t
import training_choice as c

app = t.engine()
L = c.layer(t)
FUTURE = AssertionError('future touched')


def tree(folder):
    rows = []
    for p in (folder, *sorted(folder.rglob('*'))):
        s = p.lstat()
        rows.append([str(p), s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns,
                     sha256(p.read_bytes()).hexdigest() if p.is_file() and not p.is_symlink() else None])
    return sha256(json.dumps(rows).encode()).hexdigest()


class Person:
    def __init__(self, action, folder, during=None):
        self.answers, self.during, self.said, self.out = (action, folder), during, [], None
    def action(self): return self.answers[0]
    def folder(self, action): return str(self.answers[1])
    def agree(self, text):
        self.said.append(text)
        return True
    def show(self, app, store, path):
        self.out = self.during(app, store, path) if self.during else None
    def refuse(self, text): self.said.append(text)


def unresolved_minute():
    rows = json.loads(app._fixture_minute()['proof'])['messages']
    rows = [r for r in rows if not (r['symbol'] == app.case.A and r['kind'] == 'count')]
    return app._select_minute(rows)


def nets(report):
    return {r: report['single_case']['values'][r]['net'] for r in ('local', 'A', 'B')}


class Choice(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.top = Path(self.tmp.name).resolve()
        self.home = self.top / 'user'
        self.home.mkdir()
        self.env = patch.dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home))
        self.env.start()
        self.usual = self.home / 'Enot-M1-v01'
        own = app.Episodes(self.usual)
        own.reveal(own.new())
        self.usual_before = tree(self.usual)
        self.work = self.top / 'work'
        self.work.mkdir()

    def tearDown(self):
        self.assertEqual(tree(self.usual), self.usual_before, 'usual profile changed')
        self.env.stop()
        self.tmp.cleanup()

    def session(self, action, folder, during, main=None):
        p = Person(action, folder, during)
        code = (main or L.main)(p)
        self.assertEqual(code, 0, p.said)
        return p.out

    def started(self, folder, name):
        """Did the engine begin an irreversible reveal of name (marker or disclosure)?"""
        history = folder / t.HISTORY
        return any(os.path.lexists(x) for x in (history / 'receipts' / name / app.START,
                                                history / 'disclosures' / name, history / 'sessions' / name / 'outcome'))

    # RED on the base: no saved explicit choice before reveal

    def test_red_base_reveals_without_any_choice(self):
        folder = self.work / 'base'
        def during(app_, s, path):
            n = s.new()
            pin = s.read(n)[0]
            self.assertFalse(hasattr(s, 'choose') or hasattr(s, 'choice'))
            return n, s.reveal(n, expected_pin=pin)
        n, result = self.session('new', folder, during, main=t.main)
        self.assertTrue(result)
        self.assertFalse((folder / c.CHOICES).exists())
        self.assertEqual(sorted(x.name for x in folder.iterdir()), sorted([t.MARK, t.HISTORY, t.TEMP]))

    # GREEN: two episodes, enter and skip before reveal, restart, then the unchanged scenario results

    def test_enter_and_skip_before_reveal_survive_restart(self):
        folder = self.work / 't'
        def first(app_, s, path):
            with patch.object(app.case, 'reveal', side_effect=FUTURE), patch.object(app.case, '_world', side_effect=FUTURE):
                a, b = s.new(), s.new()
                pa, pb = s.read(a)[0], s.read(b)[0]
                self.assertEqual([s.choice(a)['state'], s.choice(b)['state']], ['none', 'none'])
                with self.assertRaises(c.ChoiceRefused):
                    s.reveal(a, expected_pin=pa)          # no choice: refused before anything is reserved
                self.assertFalse(self.started(folder, a))
                ga, gb = s.choose(a, pa, 'enter'), s.choose(b, pb, 'skip')
            return a, b, pa, pb, ga, gb
        a, b, pa, pb, ga, gb = self.session('new', folder, first)
        self.assertEqual((ga['choice'], ga['pin'], gb['choice'], gb['pin']), ('enter', pa, 'skip', pb))
        self.assertEqual(sorted(x.name for x in (folder / c.CHOICES).iterdir()), sorted([f'{a}.json', f'{b}.json']))
        mark = json.loads((folder / t.MARK).read_bytes())
        self.assertEqual(mark['format'], c.PROFILE)
        body = json.loads((folder / c.CHOICES / f'{a}.json').read_bytes())
        self.assertEqual(body, dict(format=c.RECEIPT, synthetic=True, profile=mark['id'], episode=a, pin=pa,
                                    choice='enter', before_reveal=True))

        def second(app_, s, path):
            got = s.choice(a), s.choice(b)
            self.assertEqual([s.read(a)[0], s.read(b)[0]], [pa, pb])
            ra, rb = s.reveal(a, expected_pin=pa), s.reveal(b, expected_pin=pb)
            return got, nets(s.read(a)[3]), nets(s.read(b)[3]), ra, rb
        got, na, nb, ra, rb = self.session('open', folder, second)
        self.assertEqual([x['state'] for x in got], ['fixed', 'fixed'])
        self.assertEqual([got[0]['receipt'], got[1]['receipt']], [ga['receipt'], gb['receipt']])
        # The learner's choice does not change the model's scenarios: same as an episode revealed by the base.
        control = self.work / 'control'
        def base(app_, s, path):
            n = s.new()
            s.reveal(n, expected_pin=s.read(n)[0])
            return nets(s.read(n)[3])
        self.assertEqual(na, nb)
        self.assertEqual(na, self.session('new', control, base, main=t.main))

    # refusals: pin, other id, conflict, interrupted write, damaged or foreign receipt

    def test_wrong_pin_other_id_and_conflict(self):
        folder = self.work / 't'
        def during(app_, s, path):
            a, b = s.new(), s.new()
            pa, pb = s.read(a)[0], s.read(b)[0]
            out = {}
            for key, call in (('pin', lambda: s.choose(a, 'f' * 64, 'enter')), ('other', lambda: s.choose(a, pb, 'enter')
                              if pa != pb else s.choose('20000101-000000-0000000000', pa, 'enter')),
                              ('kind', lambda: s.choose(a, pa, 'buy')), ('badid', lambda: s.choose('../x', pa, 'skip'))):
                try:
                    call()
                    out[key] = 'done'
                except Exception as error:
                    out[key] = type(error).__name__
            first = s.choose(a, pa, 'skip')
            again = s.choose(a, pa, 'skip')                 # the same choice again: the same receipt
            try:
                s.choose(a, pa, 'enter')
                out['conflict'] = 'done'
            except c.ChoiceRefused:
                out['conflict'] = 'refused'
            with self.assertRaises(c.ChoiceRefused):
                s.reveal(a, expected_pin=pb if pb != pa else 'f' * 64)
            self.assertFalse(self.started(folder, a))
            return out, first, again, s.choice(a)
        out, first, again, now = self.session('new', folder, during)
        self.assertNotIn('done', out.values(), out)
        self.assertEqual(out['conflict'], 'refused')
        self.assertEqual(first, again)
        self.assertEqual(now, first)
        self.assertEqual(now['choice'], 'skip')

    def test_interrupted_write_and_damaged_receipt_never_reveal(self):
        folder = self.work / 't'
        def during(app_, s, path):
            n = s.new()
            pin = s.read(n)[0]
            with patch.object(c.os, 'link', side_effect=OSError('interrupted')):
                with self.assertRaises(OSError):
                    s.choose(n, pin, 'enter')
            left = sorted(x.name for x in (folder / c.CHOICES).iterdir())
            state = s.choice(n)['state']
            with self.assertRaises(c.ChoiceRefused):
                s.reveal(n, expected_pin=pin)
            return n, pin, left, state
        n, pin, left, state = self.session('new', folder, during)
        self.assertEqual(state, 'none')
        self.assertEqual(len(left), 1)
        self.assertRegex(left[0], c.PART.pattern)       # a leftover part is not a receipt
        self.assertFalse(self.started(folder, n))
        target = folder / c.CHOICES / f'{n}.json'
        mark = json.loads((folder / t.MARK).read_bytes())

        def corrupt(raw, how):
            target.unlink(missing_ok=True)
            target.write_bytes(raw)
        variants = {
            'truncated': c.receipt(mark['id'], n, pin, 'enter')[:-5],
            'other-profile': c.receipt('0' * 32, n, pin, 'enter'),
            'other-pin': c.receipt(mark['id'], n, 'e' * 64, 'enter'),
            'other-kind': c.receipt(mark['id'], n, pin, 'maybe'),
            'reformatted': json.dumps(json.loads(c.receipt(mark['id'], n, pin, 'enter'))).encode(),
        }
        for how, raw in variants.items():
            with self.subTest(how):
                corrupt(raw, how)
                def check(app_, s, path):
                    got = s.choice(n)
                    with self.assertRaises(c.ChoiceRefused):
                        s.reveal(n, expected_pin=pin)
                    with self.assertRaises(c.ChoiceRefused):
                        s.choose(n, pin, 'skip')
                    return got['state']
                state = self.session('open', folder, check)
                self.assertIn(state, ('damaged', 'fixed'))
                if state == 'fixed':                        # only other-pin parses: bound to another plan
                    self.assertEqual(how, 'other-pin')
                self.assertFalse(self.started(folder, n))
                self.assertEqual(target.read_bytes(), raw, 'a damaged receipt is never rewritten')
        # after removing the damaged file by hand, the same plan accepts one choice
        target.unlink()
        def recover(app_, s, path):
            s.choose(n, pin, 'enter')
            return s.reveal(n, expected_pin=pin)
        self.assertTrue(self.session('open', folder, recover))

    def test_foreign_files_in_the_choice_section_refuse_the_profile(self):
        folder = self.work / 't'
        self.session('new', folder, lambda a, s, p: None)
        outside = self.top / 'outside.json'
        outside.write_bytes(b'{}')
        for how in ('foreign', 'hardlink'):
            with self.subTest(how):
                bad = folder / c.CHOICES / ('notes.txt' if how == 'foreign' else '20260101-000000-0123456789.json')
                if how == 'foreign':
                    bad.write_bytes(b'x')
                else:
                    os.link(outside, bad)
                p = Person('open', folder, lambda a, s, path: self.fail('window shown'))
                self.assertEqual(L.main(p), 2)
                self.assertIn('Тренировка не открыта', p.said[-1])
                bad.unlink()

    # an admission refusal is not a skip and never becomes a trade

    def test_refused_attempt_is_not_a_choice_or_trade(self):
        folder = self.work / 't'
        def during(app_, s, path):
            with patch.object(app, '_fixture_minute', return_value=unresolved_minute()):
                with self.assertRaises(app.MinuteUnresolved) as refused:
                    s.new()
            name = refused.exception.name
            out = [s.choice(name)['state']]
            for call in (lambda: s.choose(name, 'f' * 64, 'skip'), lambda: s.reveal(name)):
                try:
                    call()
                    out.append('done')
                except ValueError as error:
                    out.append(type(error).__name__)
            return name, out
        name, out = self.session('new', folder, during)
        self.assertEqual(out, ['none', 'MinuteUnresolved', 'ChoiceRefused'])
        self.assertEqual(list((folder / c.CHOICES).iterdir()), [])
        self.assertFalse(self.started(folder, name))

    # old history: read separately, never migrated

    def test_format_1_profile_is_read_only_and_untouched(self):
        folder = self.work / 'old'
        def make(app_, s, path):
            done = s.new()
            s.reveal(done, expected_pin=s.read(done)[0])
            return done, s.new()
        done, open_plan = self.session('new', folder, make, main=t.main)
        before = tree(folder)
        def look(app_, s, path):
            out = dict(names=s.names(), read=nets(s.read(done)[3]), choice=[s.choice(done)['state'], s.choice(open_plan)['state']])
            pin = s.read(open_plan)[0]
            for key, call in (('new', s.new), ('choose', lambda: s.choose(open_plan, pin, 'enter')),
                              ('reveal', lambda: s.reveal(open_plan, expected_pin=pin))):
                try:
                    call()
                    out[key] = 'done'
                except c.ChoiceRefused as error:
                    out[key] = str(error)
            return out
        out = self.session('open', folder, look)
        self.assertEqual(sorted(out['names']), sorted([done, open_plan]))
        self.assertEqual(out['choice'], ['legacy', 'legacy'])
        for key in ('new', 'choose', 'reveal'):
            self.assertEqual(out[key], c.LEGACY)
        self.assertEqual(tree(folder), before, 'old profile changed: no migration')
        # and the base refuses a format-2 profile by its own mark check
        new = self.work / 'new'
        self.session('new', new, lambda a, s, p: None)
        p = Person('open', new, lambda a, s, path: self.fail('window shown'))
        self.assertEqual(t.main(p), 2)

    # the window (fake Tk): no reveal before a fixed choice; the three kinds kept apart

    def test_window_choice_panel(self):
        tk = fake_tk.install()
        folder = self.work / 't'
        def during(app_, s, path):
            root = tk.Tk()
            w = app_.Window(root, s)
            seen = {}
            w.new()
            name = w.active
            seen['plan'] = fake_tk.texts(root)
            seen['button_before'] = w.show_button.options.get('state')
            with patch.object(app.case, 'reveal', side_effect=FUTURE):
                w.reveal()                              # disabled in the window; the store refuses as well
                seen['forced_reveal'] = fake_tk.texts(root)
                self.assertFalse(self.started(folder, name))
                w.picker.set(name)
                w.open()
                [skip] = fake_tk.buttons(root, 'Мой выбор: пропуск')
                skip.invoke()
            seen['after_choice'] = fake_tk.texts(root)
            seen['button_after'] = w.show_button.options.get('state')
            w.show_button.invoke()
            seen['revealed'] = fake_tk.texts(root)
            with patch.object(app, '_fixture_minute', return_value=unresolved_minute()):
                w.new()
            seen['refused'] = fake_tk.texts(root)
            return name, seen
        name, seen = self.session('new', folder, during)
        joined = {k: '\n'.join(v) if isinstance(v, list) else v for k, v in seen.items()}
        self.assertIn('Выбор не сделан. Раскрытие недоступно', joined['plan'])
        self.assertEqual(seen['button_before'], 'disabled')
        self.assertIn('Результат скрыт', joined['forced_reveal'])
        self.assertIn('Зафиксировано до раскрытия: пропуск', joined['after_choice'])
        self.assertEqual(seen['button_after'], 'normal')
        self.assertIn('Выбор обучающегося: пропуск, зафиксирован до раскрытия', joined['revealed'])
        self.assertIn('Исполнение по вашему выбору: 0', joined['revealed'])
        self.assertIn('Результат имитации: сценарии local/A/B', joined['revealed'])
        self.assertIn('Не было допуска: выбор обучающегося невозможен. Это не пропуск и не сделка.', joined['refused'])
        self.assertEqual(json.loads((folder / c.CHOICES / f'{name}.json').read_bytes())['choice'], 'skip')

    def test_window_old_revealed_history_shows_no_choice(self):
        tk = fake_tk.install()
        folder = self.work / 'old'
        def make(app_, s, path):
            n = s.new()
            s.reveal(n, expected_pin=s.read(n)[0])
            return n
        n = self.session('new', folder, make, main=t.main)
        def during(app_, s, path):
            root = tk.Tk()
            w = app_.Window(root, s)
            w.picker.set(n)
            w.open()
            return '\n'.join(fake_tk.texts(root))
        text = self.session('open', folder, during)
        self.assertIn('не фиксировался (запись до этой версии). Задним числом не приписывается', text)


if __name__ == '__main__':
    unittest.main()
