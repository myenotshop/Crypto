"""python3 -B -m unittest -v test_training_paper

Synthetic data only, HOME is a temporary folder. The learner picks one of the plan's own paper variants before reveal
(training_paper.py) on top of the unchanged training_start.py, training_choice.py and engine.
The window runs on fake_tk (Linux, no display): not real Tk.
"""
import copy, json, os, unittest
from pathlib import Path
from unittest.mock import patch

import fake_tk
import test_training_choice as tc
import training_choice as c
import training_paper as P
import training_start as t

app, FUTURE, tree, Person, nets = tc.app, tc.FUTURE, tc.tree, tc.Person, tc.nets
C = c.layer(t)
L = P.layer(t, C)


def try_(call):
    try:
        call()
        return 'done'
    except Exception as error:
        return type(error).__name__


class Paper(tc.Choice):
    # Reuses the isolated fixture (HOME, usual profile unchanged) but not the kit-3 tests.
    def session(self, action, folder, during, main=None):
        return super().session(action, folder, during, main=main or L.main)

    def test_red_kit3_binary_enter_names_no_variant_and_no_money(self):
        folder = self.work / 'k3'
        def during(app_, s, path):
            n = s.new()
            pin = s.read(n)[0]
            self.assertEqual(try_(lambda: s.choose(n, pin, 'enter', 'A')), 'TypeError')   # no variant argument
            got = s.choose(n, pin, 'enter')
            s.reveal(n, expected_pin=pin)
            return n, got, s.read(n)[3]
        n, got, report = self.session('new', folder, during, main=C.main)
        body = json.loads((folder / c.CHOICES / f'{n}.json').read_bytes())
        self.assertNotIn('variant', body)
        self.assertNotIn('variant', got)
        # local and A both entered with different nets: a binary «enter» cannot name the learner's own money.
        values = report['single_case']['values']
        self.assertEqual({r for r in ('local', 'A', 'B') if values[r]['state'] == 'closed'}, {'local', 'A'})
        self.assertNotEqual(values['local']['net'], values['A']['net'])

    def test_plan_variants_come_from_the_plan_only(self):
        folder = self.work / 't'
        def during(app_, s, path):
            with patch.object(app.case, 'reveal', side_effect=FUTURE), patch.object(app.case, '_world', side_effect=FUTURE):
                n = s.new()
                return P.variants(s.read(n)[2])
        v = self.session('new', folder, during)
        self.assertEqual({r: (x['enter'], x['ideas']) for r, x in v.items()},
                         {'local': (True, [app.case.A, app.case.B]), 'A': (True, [app.case.B]), 'B': (False, [])})

    def test_two_variants_and_skip_before_reveal_then_own_results_after_restart(self):
        folder = self.work / 't'
        def first(app_, s, path):
            with patch.object(app.case, 'reveal', side_effect=FUTURE), patch.object(app.case, '_world', side_effect=FUTURE):
                a, b, k = s.new(), s.new(), s.new()
                pa, pb, pk = (s.read(x)[0] for x in (a, b, k))
                self.assertEqual({s.choice(x)['state'] for x in (a, b, k)}, {'none'})
                with self.assertRaises(P.ChoiceRefused):
                    s.reveal(a, expected_pin=pa)
                with self.assertRaises(P.ChoiceRefused):
                    s.choose(a, pa, 'enter', 'B')          # a pass-only variant is not an entry
                self.assertFalse((folder / P.CHOICES / f'{a}.json').exists())
                got = s.choose(a, pa, 'enter', 'local'), s.choose(b, pb, 'enter', 'A'), s.choose(k, pk, 'skip')
            return (a, b, k), (pa, pb, pk), got
        names, pins, got = self.session('new', folder, first)
        a, b, k = names
        self.assertEqual([(g['choice'], g['variant']) for g in got], [('enter', 'local'), ('enter', 'A'), ('skip', None)])
        mark = json.loads((folder / t.MARK).read_bytes())
        self.assertEqual(mark['format'], P.PROFILE)
        body = json.loads((folder / P.CHOICES / f'{b}.json').read_bytes())
        self.assertEqual(set(body), {'format', 'synthetic', 'profile', 'episode', 'pin', 'choice', 'variant',
                                     'variant_rows', 'before_reveal'})
        self.assertEqual((body['format'], body['profile'], body['episode'], body['pin'], body['variant']),
                         (P.RECEIPT, mark['id'], b, pins[1], 'A'))

        def second(app_, s, path):
            again = [s.choice(x) for x in names]
            for x, pin in zip(names, pins):
                s.reveal(x, expected_pin=pin)
            return again, [(s.choice(x), s.read(x)) for x in names]
        again, after = self.session('open', folder, second)
        self.assertEqual([g['receipt'] for g in again], [g['receipt'] for g in got])
        lines = [P.paper_result(g, r[2], r[3]) for g, r in after]
        self.assertEqual(lines[0], dict(kind='money', role='local', net=6, fees=2, paid=61, symbol=app.case.A))
        self.assertEqual(lines[1], dict(kind='money', role='A', net=-7, fees=2, paid=71, symbol=app.case.B))
        self.assertEqual(lines[2], dict(kind='skip', net=0))
        # The model's grid is not rewritten: the same as an episode revealed by the base start.
        control = self.work / 'control'
        def base(app_, s, path):
            n = s.new()
            s.reveal(n, expected_pin=s.read(n)[0])
            return nets(s.read(n)[3])
        grid = self.session('new', control, base, main=t.main)
        self.assertEqual([nets(r[3]) for _, r in after], [grid] * 3)

    def test_wrong_variant_conflict_and_no_choice_after_reveal_started(self):
        folder = self.work / 't'
        def during(app_, s, path):
            n, m = s.new(), s.new()
            pin, pm = s.read(n)[0], s.read(m)[0]
            out = {key: try_(call) for key, call in (
                ('unknown', lambda: s.choose(n, pin, 'enter', 'C')), ('none', lambda: s.choose(n, pin, 'enter')),
                ('skip-variant', lambda: s.choose(n, pin, 'skip', 'A')), ('pass-only', lambda: s.choose(n, pin, 'enter', 'B')),
                ('pin', lambda: s.choose(n, 'f' * 64, 'enter', 'A')), ('kind', lambda: s.choose(n, pin, 'buy', 'A')))}
            self.assertEqual(list((folder / P.CHOICES).iterdir()), [])
            first = s.choose(n, pin, 'enter', 'A')
            out['same'] = s.choose(n, pin, 'enter', 'A') == first
            out['other-variant'] = try_(lambda: s.choose(n, pin, 'enter', 'local'))
            out['to-skip'] = try_(lambda: s.choose(n, pin, 'skip'))
            # an interrupted reveal: the engine's marker exists, the future was never shown
            s.choose(m, pm, 'skip')
            with patch.object(app.case, 'reveal', side_effect=OSError('crash')):
                out['crash'] = try_(lambda: s.reveal(m, expected_pin=pm))
            self.assertTrue(self.started(folder, m))
            out['after-start'] = try_(lambda: s.choose(m, pm, 'enter', 'A'))
            return out, first
        out, first = self.session('new', folder, during)
        for key in ('unknown', 'none', 'skip-variant', 'pass-only', 'pin', 'kind', 'other-variant', 'to-skip', 'after-start'):
            self.assertEqual(out[key], 'ChoiceRefused', key)
        self.assertTrue(out['same'])
        self.assertEqual(out['crash'], 'OSError')

    def test_interrupted_write_and_damaged_receipt_never_reveal(self):
        folder = self.work / 't'
        def during(app_, s, path):
            n = s.new()
            pin = s.read(n)[0]
            with patch.object(P.os, 'link', side_effect=OSError('interrupted')):
                self.assertEqual(try_(lambda: s.choose(n, pin, 'enter', 'local')), 'OSError')
            state = s.choice(n)['state']
            self.assertEqual(try_(lambda: s.reveal(n, expected_pin=pin)), 'ChoiceRefused')
            return n, pin, state, P.variants(s.read(n)[2])
        n, pin, state, v = self.session('new', folder, during)
        self.assertEqual(state, 'none')
        [left] = list((folder / P.CHOICES).iterdir())
        self.assertRegex(left.name, P.PART.pattern)
        left.unlink()
        self.assertFalse(self.started(folder, n))
        mark = json.loads((folder / t.MARK).read_bytes())['id']
        target = folder / P.CHOICES / f'{n}.json'
        bad = {
            'truncated': P.receipt(mark, n, pin, 'enter', 'A', v['A']['rows'])[:-5],
            'swapped-rows': P.receipt(mark, n, pin, 'enter', 'A', v['local']['rows']),
            'pass-only': P.receipt(mark, n, pin, 'enter', 'B', v['B']['rows']),
            'other-profile': P.receipt('0' * 32, n, pin, 'enter', 'A', v['A']['rows']),
            'skip-with-variant': P.receipt(mark, n, pin, 'skip', 'A', v['A']['rows']),
            'kit3-receipt': c.receipt(mark, n, pin, 'enter'),
            'reformatted': json.dumps(json.loads(P.receipt(mark, n, pin, 'enter', 'A', v['A']['rows']))).encode(),
        }
        for how, raw in bad.items():
            with self.subTest(how):
                target.write_bytes(raw)
                def check(app_, s, path):
                    with patch.object(app.case, 'reveal', side_effect=FUTURE):
                        self.assertEqual(try_(lambda: s.reveal(n, expected_pin=pin)), 'ChoiceRefused')
                    self.assertEqual(try_(lambda: s.choose(n, pin, 'skip')), 'ChoiceRefused')
                    return s.choice(n)['state']
                self.assertEqual(self.session('open', folder, check), 'damaged')
                self.assertFalse(self.started(folder, n))
                self.assertEqual(target.read_bytes(), raw, 'a damaged receipt is never rewritten')
                target.unlink()
        self.assertTrue(self.session('open', folder, lambda a, s, p: (s.choose(n, pin, 'enter', 'A'),
                                                                     s.reveal(n, expected_pin=pin))))

    def test_foreign_anchor_before_reveal_refuses_without_future(self):
        folder = self.work / 't'
        def during(app_, s, path):
            n = s.new()
            pin = s.read(n)[0]
            got = s.choose(n, pin, 'enter', 'local')
            return n, pin, got
        n, pin, got = self.session('new', folder, during)
        anchor = folder / P.CHOICES / f'{n}.reveal.json'
        mark = json.loads((folder / t.MARK).read_bytes())['id']
        for raw in (b'{}\n', json.dumps(dict(format=P.REVEAL, synthetic=True, profile=mark, episode=n, pin=pin,
                                             receipt='0' * 64), indent=1).encode() + b'\n'):
            with self.subTest(raw=raw[:20]):
                anchor.write_bytes(raw)
                def check(a, s, p):
                    with patch.object(app.case, 'reveal', side_effect=FUTURE), patch.object(app.case, '_world', side_effect=FUTURE):
                        return s.choice(n)['state'], try_(lambda: s.reveal(n, expected_pin=pin))
                self.assertEqual(self.session('open', folder, check), ('damaged', 'ChoiceRefused'))
                self.assertFalse(self.started(folder, n))
                self.assertEqual(anchor.read_bytes(), raw)
                anchor.unlink()
        self.assertEqual(self.session('open', folder, lambda a, s, p: s.choice(n)), got)

    def test_after_reveal_lost_or_changed_receipt_gives_no_money(self):
        folder = self.work / 't'
        def during(app_, s, path):
            n = s.new()
            pin = s.read(n)[0]
            s.choose(n, pin, 'enter', 'A')
            s.reveal(n, expected_pin=pin)
            return n, pin, P.variants(s.read(n)[2])
        n, pin, v = self.session('new', folder, during)
        mark = json.loads((folder / t.MARK).read_bytes())['id']
        target, anchor = folder / P.CHOICES / f'{n}.json', folder / P.CHOICES / f'{n}.reveal.json'
        raw, held = target.read_bytes(), anchor.read_bytes()
        def look(a, s, p):
            pin_, result, before, report = s.read(n)
            got = s.choice(n)
            return got['state'], P.paper_result(got, before, report)['kind'], try_(lambda: s.choose(n, pin, 'enter', 'local'))
        for how in ('other-variant', 'removed', 'anchor-removed'):
            with self.subTest(how):
                if how == 'other-variant':
                    target.write_bytes(P.receipt(mark, n, pin, 'enter', 'local', v['local']['rows']))
                elif how == 'removed':
                    target.unlink()
                else:
                    anchor.unlink()
                self.assertEqual(self.session('open', folder, look), ('damaged', 'damaged', 'ChoiceRefused'))
                target.unlink(missing_ok=True)
                target.write_bytes(raw)
                if not anchor.exists():
                    anchor.write_bytes(held)
        self.assertEqual(self.session('open', folder, look)[:2], ('fixed', 'money'))

    def test_unconfirmed_account_is_not_money(self):
        folder = self.work / 't'
        def during(app_, s, path):
            n = s.new()
            pin = s.read(n)[0]
            s.choose(n, pin, 'enter', 'local')
            s.reveal(n, expected_pin=pin)
            return s.choice(n), s.read(n)
        got, (_, _, before, report) = self.session('new', folder, during)
        def changed(edit):
            r = copy.deepcopy(report)
            edit(r)
            return P.paper_result(got, before, r)
        cases = {
            'no-single-case': lambda r: r.update(single_case=None, status='unproven_exit'),
            'held': lambda r: r['single_case']['values']['local'].update(state='open', net=None),
            'status': lambda r: r.update(status='unproven_exit'),
            'other-instrument': lambda r: r['single_case']['values']['local'].update(key=['case:snap', 'TEST-C#1']),
            'no-fees': lambda r: r['single_case']['values']['local'].update(fees=None),
        }
        for how, edit in cases.items():
            with self.subTest(how):
                line = changed(edit)
                self.assertEqual(line['kind'], 'unconfirmed')
                self.assertNotIn('net', line)
        self.assertEqual(P.paper_result(got, before, report)['kind'], 'money')
        self.assertEqual(P.paper_result(dict(got, variant_rows='0' * 64), before, report)['kind'], 'damaged')

    def test_refused_attempt_is_not_a_choice_or_trade(self):
        folder = self.work / 't'
        def during(app_, s, path):
            with patch.object(app, '_fixture_minute', return_value=tc.unresolved_minute()):
                with self.assertRaises(app.MinuteUnresolved) as refused:
                    s.new()
            name = refused.exception.name
            return name, [s.choice(name)['state'], try_(lambda: s.choose(name, 'f' * 64, 'enter', 'A')),
                          try_(lambda: s.choose(name, 'f' * 64, 'skip')), try_(lambda: s.reveal(name))]
        name, out = self.session('new', folder, during)
        self.assertEqual(out, ['none', 'MinuteUnresolved', 'MinuteUnresolved', 'ChoiceRefused'])
        self.assertEqual(list((folder / P.CHOICES).iterdir()), [])
        self.assertFalse(self.started(folder, name))

    def test_formats_1_and_2_read_only_never_given_a_variant(self):
        old, mid = self.work / 'f1', self.work / 'f2'
        def make1(a, s, p):
            done = s.new()
            s.reveal(done, expected_pin=s.read(done)[0])
            return done, s.new()
        f1 = self.session('new', old, make1, main=t.main)
        def make2(a, s, p):
            done, skip, open_ = s.new(), s.new(), s.new()
            for x, kind in ((done, 'enter'), (skip, 'skip')):
                pin = s.read(x)[0]
                s.choose(x, pin, kind)
                s.reveal(x, expected_pin=pin)
            return done, skip, open_
        f2 = self.session('new', mid, make2, main=C.main)
        before = tree(old), tree(mid)
        def look(a, s, p):
            names = s.names()
            out = dict(format=s.format, names=sorted(names), choices=[])
            for x in names:
                pin, result, b, report = s.read(x)
                got = s.choice(x)
                out['choices'].append((got['state'], got.get('choice'), got.get('variant'),
                                       P.paper_result(got, b, report)['kind']))
            open_ = [x for x in names if s.read(x)[1] is None][0]
            pin = s.read(open_)[0]
            for key, call in (('new', s.new), ('choose', lambda: s.choose(open_, pin, 'enter', 'A')),
                              ('skip', lambda: s.choose(open_, pin, 'skip')), ('reveal', lambda: s.reveal(open_, expected_pin=pin))):
                try:
                    call()
                    out[key] = 'done'
                except P.ChoiceRefused as error:
                    out[key] = str(error)
            return out
        one, two = self.session('open', old, look), self.session('open', mid, look)
        self.assertEqual((one['format'], two['format']), (1, 2))
        self.assertEqual(one['names'], sorted(f1))
        self.assertEqual(sorted(one['choices']), [('legacy', None, None, 'legacy')] * 2)
        self.assertEqual(sorted(two['choices'], key=str), sorted([('legacy', 'enter', None, 'legacy'), ('legacy', 'skip', None, 'legacy'),
                                                         ('legacy', None, None, 'legacy')], key=str))
        for out in (one, two):
            for key in ('new', 'choose', 'skip', 'reveal'):
                self.assertEqual(out[key], P.LEGACY, key)
        self.assertEqual((tree(old), tree(mid)), before, 'old profiles changed: no migration')
        # old starts refuse a format-3 profile by their own mark check
        new = self.work / 'f3'
        self.session('new', new, lambda a, s, p: None)
        for main in (t.main, C.main):
            p = Person('open', new, lambda a, s, path: self.fail('window shown'))
            self.assertEqual(main(p), 2)

    def test_window_two_variants_skip_and_legacy(self):
        tk = fake_tk.install()
        folder = self.work / 't'
        names = app.case.NAMES
        def during(app_, s, path):
            root = tk.Tk()
            w = app_.Window(root, s)
            seen = {}
            w.new()
            name = w.active
            seen['plan'] = '\n'.join(fake_tk.texts(root))
            seen['button_before'] = w.show_button.options.get('state')
            seen['offered'] = {r: len(fake_tk.buttons(root, f'Мой выбор: вход как «{names[r]}» ({x})'))
                               for r, x in (('local', f'{app.case.A}, {app.case.B}'), ('A', app.case.B), ('B', ''))}
            with patch.object(app.case, 'reveal', side_effect=FUTURE):
                w.reveal()
                self.assertFalse(self.started(folder, name))
            w.picker.set(name)
            w.open()
            [pick] = fake_tk.buttons(root, f'Мой выбор: вход как «{names["A"]}» ({app.case.B})')
            pick.invoke()
            seen['after_choice'] = '\n'.join(fake_tk.texts(root))
            seen['button_after'] = w.show_button.options.get('state')
            w.show_button.invoke()
            seen['revealed'] = '\n'.join(fake_tk.texts(root))
            return name, seen
        name, seen = self.session('new', folder, during)
        self.assertIn('Выбор не сделан. Раскрытие недоступно', seen['plan'])
        self.assertIn(f'«{names["B"]}»: без входа по плану — это не вариант входа', seen['plan'])
        self.assertEqual(seen['offered'], {'local': 1, 'A': 1, 'B': 0})
        self.assertEqual(seen['button_before'], 'disabled')
        self.assertIn(f'Зафиксировано до раскрытия: вход по варианту «{names["A"]}»', seen['after_choice'])
        self.assertEqual(seen['button_after'], 'normal')
        self.assertIn(f'Выбор обучающегося: вход по варианту «{names["A"]}», зафиксирован до раскрытия', seen['revealed'])
        self.assertIn(f'Итог выбранного варианта в проверенной имитации после комиссий: {app.case.B} · вложено 71 · '
                      'комиссии 2 · чистыми -7', seen['revealed'])
        self.assertIn('Лучший вариант после исхода не подставляется', seen['revealed'])
        self.assertNotIn('чистыми +6', seen['revealed'].split('Ваш выбор (бумажный')[1])
        # a kit-3 profile in the new window: binary choice shown as it was, no variant, no money
        mid = self.work / 'f2'
        def make2(a, s, p):
            n = s.new()
            pin = s.read(n)[0]
            s.choose(n, pin, 'enter')
            s.reveal(n, expected_pin=pin)
            return n
        n = self.session('new', mid, make2, main=C.main)
        def look(app_, s, path):
            root = tk.Tk()
            w = app_.Window(root, s)
            w.picker.set(n)
            w.open()
            return '\n'.join(fake_tk.texts(root))
        text = self.session('open', mid, look)
        self.assertIn('Выбор обучающегося (прежняя версия): вход; конкретный вариант не фиксировался', text)
        self.assertNotIn('Итог выбранного варианта', text)


# Do not rerun the kit-3 tests through the inherited base class.
for _name in [x for x in vars(tc.Choice) if x.startswith('test_')]:
    if _name not in vars(Paper):
        setattr(Paper, _name, None)


if __name__ == '__main__':
    unittest.main()
