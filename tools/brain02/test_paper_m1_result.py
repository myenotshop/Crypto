"""RADAR_JS=<base>/screener/radar/radar.js python3 -m unittest -v test_paper_m1_result"""
import copy, json, os, random, subprocess, sys, tempfile, unittest
import paper_m1_result as A

M, T0 = 60000, 1766664000000
JS = r"""
const fs=require('fs'),vm=require('vm');
const {Radar,Paper}=vm.runInNewContext(fs.readFileSync(process.env.RADAR_JS,'utf8')+'\n;({Radar,Paper})');
const jobs=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(jobs.map(job=>{
  let st=Paper.fresh();const states=[];
  for(const s of job){
    const res=s.rows.map(([sym,k])=>[sym,Radar.series(k,s.T)]);
    const books=new Map(s.rows.map(([sym])=>[sym,{bidPrice:99.99,askPrice:100.01,time:s.now-2}]));
    st=JSON.parse(JSON.stringify(Paper.step(st,{T:s.T,now:s.now,res,books},s.historical)));
    states.push(st);
  }
  return states;})));
"""


def market(sign, tail):
    """Close by boundary minute n (T0+n*M). Minutes up to 0 make a trend, then `tail`."""
    def close(n):
        return tail.get(n, '100') if n > 0 else f'{100 + sign * .14 * max(0, 15 + n):.2f}'
    return close


def snap(n, rows, late=2222, historical=False):
    T = T0 + n * M
    return {'T': T, 'now': T + late, 'historical': historical, 'rows': [
        [s, [[T - (95 - i) * M, '0', '0', '0', f(n - 94 + i), '0', T - (94 - i) * M - 1, '30000']
             for i in range(95)]] for s, f in rows]}


def paper(*jobs):
    env = os.environ.copy()
    env.setdefault('RADAR_JS', os.path.join(os.path.dirname(__file__),'..','..','screener','radar','radar.js'))
    p = subprocess.run(['node', '-e', JS], input=json.dumps(jobs), capture_output=True, text=True, check=True, env=env)
    return json.loads(p.stdout)


def bar(f, n, sym='ETHUSDT', wait=500):
    t = T0 + n * M
    return {'symbol': sym, 'open_time': t - M, 'close_time': t - 1, 'close': f(n), 'received_at': t + wait}


def plan(state, journal='qa'):
    row = copy.deepcopy(state['log'][0])
    return {'journal': journal, 'saved_at': int(row['now']) + 100, 'row': row}


def result(state, p, i=0, journal='qa'):
    return {'journal': journal, 'plan_sha256': p and A.digest(p['row']),
            'recorded_at': max(state['last'],state['log'][i]['now']) + 3000, 'last': state['last'], 'row': copy.deepcopy(state['log'][i])}


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        L = market(1, {2: '100.37', 3: '55', 4: '66', 5: '101.93', 6: '77'})
        S = market(-1, {2: '0.08516', 3: '0.05', 4: '0.06', 5: '0.08575', 6: '0.07'})
        e = 'ETHUSDT'
        cls.L, cls.S = staticmethod(L), staticmethod(S)
        (cls.long, cls.short, cls.restore, cls.skip, cls.stale, cls.gap, cls.gap2, cls.hist, cls.far) = paper(
            [snap(n, [(e, L)]) for n in (0, 2, 5)],
            [snap(n, [(e, S)]) for n in (0, 2, 5)],
            [snap(0, [(e, L)]), snap(6, [('SOLUSDT', L)]), snap(10, [(e, L)])],
            [snap(0, [(e, lambda n: '100')])],
            [snap(0, [(e, L)], late=M)],
            [snap(0, [(e, L)]), snap(97, [(e, L)])],
            [snap(0, [(e, L)]), snap(2, [(e, L)]), snap(100, [(e, L)])],
            [snap(n, [(e, L)], historical=True) for n in (0, 2, 5)],
            [snap(n, [(e, L)]) for n in (0, 2, 98)])

    def setUp(self):
        self.p = plan(self.long[0])
        self.r = result(self.long[2], self.p)
        self.c = [bar(self.L, n) for n in range(1, 7)]

    def one(self, p=None, c=None, r=None):
        rep = A.reconcile([self.p] if p is None else p, self.c if c is None else c,
                          [self.r] if r is None else r)
        self.assertEqual(rep['rejected'], [])
        self.assertEqual(len(rep['items']), 1)
        return rep['items'][0]

    def expect(self, item, verdict, *reasons):
        self.assertEqual((item['verdict'], item['reasons']), (verdict, sorted(reasons)))
        if verdict != 'confirmed':
            self.assertIsNone(item['pnl'])

    def test_long_and_short_different_prices(self):
        x = self.one()
        self.expect(x, 'confirmed')
        self.assertEqual((x['side'], self.r['row']['entry'], self.r['row']['exit']), (1, 100.37, 101.93))
        self.assertAlmostEqual(x['pnl']['net'], 1.413161303178, 9)      # 100(r-1)-0.07(1+r)
        p = plan(self.short[0])
        y = self.one([p], [bar(self.S, n) for n in (2, 5)], [result(self.short[2], p)])
        self.expect(y, 'confirmed')
        self.assertEqual(y['side'], -1)
        # Same prices as the published HQ-PAPER-01 table
        for k, v in dict(gross=-.69281, fees=.10035, slip=.04014, net=-.83330).items():
            self.assertAlmostEqual(y['pnl'][k], v, 5)

    def test_skip_and_stale_have_no_pnl(self):
        for st in (self.skip, self.stale):
            r = result(st[0], None)
            self.expect(self.one([], [], [r]), 'no_trade', r['row']['status'])
            other = copy.deepcopy(r)
            other['row']['now'] += 1
            self.expect(self.one([], [], [r, other]), 'error', 'conflicting_results')
            r['row']['net'] = 0
            self.expect(self.one([], [], [r]), 'error', 'no_trade_with_trade_fields')
        r = result(self.skip[0], None)
        rep = A.reconcile([self.p], self.c, [r])
        self.assertIn('no_trade_but_plan_exists', rep['items'][0]['reasons'])
        r['plan_sha256'] = A.digest(self.p['row'])
        self.expect(self.one(r=[r]), 'error', 'status_contradicts_plan')

    def test_break_and_restore(self):
        self.assertEqual([s['log'][0]['status'] for s in self.restore], ['planned', 'planned', 'closed'])
        x = self.one(r=[result(s, self.p) for s in self.restore])
        self.expect(x, 'confirmed')
        self.assertEqual(x['pnl'], self.one()['pnl'])
        x = self.one(r=[result(s, self.p) for s in self.long])       # planned, entered, closed
        self.expect(x, 'confirmed')
        self.assertEqual((x['copies'], x['distinct']), (3, 3))
        self.expect(self.one(r=[result(self.far[2], self.p)]), 'confirmed')  # entry left the window, exit has not

    def test_unfinished_and_gap(self):
        self.expect(self.one(r=[result(self.long[0], self.p)]), 'unprovable', 'status_planned')
        self.expect(self.one(r=[result(self.long[1], self.p)]), 'unprovable', 'status_entered')
        self.expect(self.one(r=[]), 'unprovable', 'no_result')
        for st in (self.gap[1], self.gap2[2]):
            r = result(st, self.p)
            self.assertEqual(r['row']['status'], 'gap')
            self.expect(self.one(r=[r]), 'unprovable', 'status_gap')  # candles exist, still no P&L
            r['last'] -= M
            self.expect(self.one(r=[r]), 'error', 'status_gap', 'status_too_early')

    def test_lost_entry_and_boolean_side(self):
        x = self.one(r=[result(self.long[1], self.p), result(self.gap[1], self.p)])
        self.expect(x, 'error', 'entry_lost', 'status_gap')
        self.p['row']['side'] = True
        rep = A.reconcile([self.p], [], [])
        self.assertEqual(rep['rejected'][0]['reason'], 'plan_side')

    def test_missing_minute_is_not_replaced(self):
        for n, k in ((2, 'entry'), (5, 'exit')):
            c = [b for b in self.c if b['open_time'] != T0 + (n - 1) * M]
            self.assertEqual(len(c), 5)
            self.expect(self.one(c=c), 'unprovable', 'missing_close_' + k)
        r = copy.deepcopy(self.r)
        r['row']['exit'] = 66                                         # neighbour minute
        x = self.one(r=[r])
        self.assertEqual(x['verdict'], 'error')
        self.assertIn('wrong_exit', x['reasons'])

    def test_wrong_pair(self):
        self.expect(self.one(c=[bar(self.L, n, 'SOLUSDT') for n in (2, 5)]), 'unprovable',
                    'missing_close_entry', 'missing_close_exit')
        self.r['row']['symbol'] = 'SOLUSDT'
        self.expect(self.one(), 'error', 'plan_changed_symbol')

    def test_exclusions_from_real_paper_are_frozen_through_close(self):
        rows = [('ETHUSDT', self.L), ('SOLUSDT', self.S), ('SOLUSDT', self.L)]
        states, = paper([snap(0,rows),snap(2,rows[:1]),snap(5,rows[:1])])
        p = plan(states[0])
        self.assertEqual((p['row']['symbol'],p['row']['seriesConflicts'],p['row']['checked']),
                         ('ETHUSDT',1,1))
        r = result(states[-1],p)
        self.expect(self.one([p],r=[r]),'confirmed')
        for field in ('seriesConflicts','quoteConflicts'):
            wrong = copy.deepcopy(r)
            wrong['row'][field] += 1
            self.expect(self.one([p],r=[wrong]),'error','plan_changed_exclusions')
        for change in ({'quoteConflicts':1},{'seriesConflicts':True},{'seriesConflicts':-1}):
            with self.assertRaises(A.Bad):
                A.check_plan(dict(p,row=p['row']|change))

    def test_disputed_only_is_skip_not_hidden_or_a_trade(self):
        states, = paper([snap(0,[('ETHUSDT',self.L),('ETHUSDT',self.S)])])
        r = result(states[0],None)
        self.assertEqual((r['row']['checked'],r['row']['seriesConflicts']),(0,1))
        self.expect(self.one([],[],[r]),'no_trade','skip')
        del r['row']['quoteConflicts']
        self.assertEqual(self.one([],[],[r])['verdict'],'error')

    def test_changed_target_or_schedule(self):
        for k, v in (('exitAt', T0 + 6 * M), ('entryAt', T0 + 3 * M), ('side', -1), ('score', 1),
                     ('now', T0 + 1), ('historical', True), ('eligible', True)):
            r = copy.deepcopy(self.r)
            r['row'][k] = v
            x = self.one(r=[r])
            self.assertEqual(x['verdict'], 'error', k)
            self.assertIn('plan_changed_' + k, x['reasons'])
        self.r['row']['target'] = 105
        self.expect(self.one(), 'error', 'result_fields')
        self.p['row']['exitAt'] += M                                  # plan itself breaks the rule
        rep = A.reconcile([self.p], self.c, [])
        self.assertEqual(rep['rejected'], [{'input': 'plan', 'index': 0, 'reason': 'plan_schedule'}])

    def test_each_number_is_checked(self):
        for k in ('gross', 'fees', 'slip', 'net'):
            for c in (self.c, []):
                r = copy.deepcopy(self.r)
                r['row'][k] += 1e-6
                x = self.one(c=c, r=[r])
                self.assertEqual(x['verdict'], 'error')
                self.assertIn('arithmetic_' + k, x['reasons'])
        self.r['row']['entry'] = 100.38
        self.assertIn('wrong_entry', self.one()['reasons'])

    def test_repeat_and_contradiction(self):
        later = copy.deepcopy(self.r)
        later['recorded_at'] += M
        x = self.one(r=[self.r, later])
        self.expect(x, 'confirmed')
        self.assertEqual((x['copies'], x['distinct']), (2, 1))
        later['row']['net'] += .5
        self.expect(self.one(r=[self.r, later]), 'error', 'arithmetic_net', 'conflicting_results')
        gap = result(self.gap[1], self.p)
        x = self.one(r=[self.r, gap])
        self.assertEqual(x['verdict'], 'error')
        self.assertIn('conflicting_results', x['reasons'])
        back = result(self.long[1], self.p)
        back['last'] = self.r['last'] + M
        back['recorded_at'] += 9 * M
        self.expect(self.one(r=[self.r, back]), 'error', 'status_regressed')

    def test_binding_is_explicit(self):
        self.r['plan_sha256'] = None                                  # same pair and time is not enough
        rep = A.reconcile([self.p], self.c, [self.r])
        self.assertEqual([(x['verdict'], x['reasons']) for x in rep['items']],
                         [('unprovable', ['no_plan_reference']), ('unprovable', ['no_result'])])
        self.assertTrue(all(x['manual_link'] is None for x in rep['items']))
        self.r['plan_sha256'] = '0' * 64
        self.assertEqual(A.reconcile([self.p], self.c, [self.r])['items'][0]['reasons'], ['plan_not_found'])
        self.r['plan_sha256'], self.r['journal'] = A.digest(self.p['row']), 'other'
        self.assertEqual(A.reconcile([self.p], self.c, [self.r])['items'][0]['reasons'],
                         ['plan_from_other_journal'])
        self.r['manual_id'] = 'card-1'
        self.assertEqual(A.reconcile([self.p], self.c, [self.r])['rejected'][0]['reason'], 'result_envelope')

    def test_plan_must_precede_entry(self):
        late = dict(self.p, saved_at=self.p['row']['entryAt'])
        self.expect(self.one([late]), 'unprovable', 'plan_saved_after_entry')
        self.expect(self.one([late, self.p]), 'confirmed')            # first saved copy counts
        p = plan(self.hist[0])
        self.expect(self.one([p], r=[result(self.hist[2], p)]), 'unprovable', 'historical_plan')
        q = copy.deepcopy(self.p)
        q['row']['score'] += 1
        rep = A.reconcile([self.p, q], self.c, [self.r])
        self.assertEqual(rep['counts']['error'], 2)

    def test_candle_evidence(self):
        self.expect(self.one(c=self.c + self.c), 'confirmed')
        self.expect(self.one(c=self.c + [dict(self.c[4], close='101.94')]), 'unprovable', 'conflicting_close_exit')
        for k, v, why in (('received_at', self.c[4]['close_time'], 'close_premature'),
                          ('close_time', self.c[4]['close_time'] + 1, 'close_minute'),
                          ('close', 101.93, 'close_price'), ('close', '0', 'close_price'),
                          ('symbol', '<img>USDT', 'close_symbol')):
            rep = A.reconcile([self.p], self.c[:4] + [dict(self.c[4], **{k: v})], [self.r])
            self.assertEqual(rep['rejected'][0]['reason'], why)
            self.assertEqual(rep['items'][0]['reasons'], ['missing_close_exit'])

    def test_bad_records_do_not_stop_the_rest_or_leak(self):
        secret = 'SECRET-TEXT'
        rep = A.reconcile([None, {'journal': secret}, self.p], self.c, [[], secret, {'row': secret}, self.r])
        self.assertEqual((rep['counts']['confirmed'], len(rep['rejected'])), (1, 5))
        self.assertNotIn(secret, json.dumps(rep))
        for v in (float('nan'), float('inf'), 10**400, None, True, '1', [], {}):
            r = copy.deepcopy(self.r)
            r['row']['net'] = v
            self.assertEqual(self.one(r=[r])['verdict'], 'error')

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            def run(*blobs):
                names = []
                for i, b in enumerate(blobs):
                    names.append(os.path.join(d, str(i)))
                    with open(names[-1], 'wb') as f:
                        f.write(b if type(b) is bytes else json.dumps(b).encode())
                p = subprocess.run([sys.executable, A.__file__, *names], capture_output=True, text=True)
                self.assertEqual(p.stderr, '')
                return p.returncode, json.loads(p.stdout)
            self.assertEqual(run([self.p], self.c, [self.r])[0], 0)
            self.assertEqual(run([self.p], self.c, [dict(self.r, journal='x')])[0], 1)
            for bad in (b'\xff', b'[' * 200000, b'[NaN]', b'[{"a":1,"a":2}]', b'{}'):
                code, out = run(bad, [], [])
                self.assertEqual((code, list(out)), (2, ['fatal']))

    def test_random_against_real_paper(self):
        rnd, jobs, want = random.Random(14), [], []
        for i in range(300):
            sign, dec = rnd.choice((1, -1)), rnd.randint(0, 8)
            base = 10 ** rnd.uniform(-dec / 2, 5)
            tail = {n: f'{max(base * rnd.uniform(.7, 1.4), 10**-dec):.{dec}f}' for n in range(1, 13)}
            f = market(sign, tail)
            stops = rnd.choice(((0, 2, 5), (0, 5), (0, 3, 7), (0, 12)))
            jobs.append([snap(n, [('ETHUSDT', f)]) for n in stops])
            want.append((sign, f))
        for (sign, f), states in zip(want, paper(*jobs)):
            p = plan(states[0])
            x = self.one([p], [bar(f, n) for n in range(1, 13)], [result(s, p) for s in states])
            self.expect(x, 'confirmed')
            self.assertEqual(x['side'], sign)


if __name__ == '__main__':
    unittest.main()
