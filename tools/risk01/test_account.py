"""R1-R10 from CONDITIONS.md. All limits and prices here are invented for tests."""
import json
import random
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from account import Account, Book, TornTail, canon
from audit import recount

LIMITS = dict(order_risk='50', total_risk='80', drawdown='100', mark_age_ms=1000,
              day_loss='100', exposure='100000', day_offset_min=0)
DAY = 86_400_000


class Feed:
    """Builds events with fresh ids and a moving clock."""
    def __init__(self, target, clock=0):
        self.target, self.t, self.n = target, clock, 0

    def make(self, kind, **x):
        self.n += 1
        self.t += x.pop('after', 1)
        return dict(dict(type=kind, event_id=f'e{self.n}', occurred_ms=self.t, received_ms=self.t), **x)

    def send(self, kind, **x):
        return self.target.apply(self.make(kind, **x))

    def order(self, cid='A', **x):
        return self.send('order', **dict(dict(
            command_id=cid, symbol='X', side=1, qty='1', price='100', stop='90', stop_slip='1',
            fee_rate='0.001', margin='1', other_cost='0', expires_ms=10**9), **x))

    def fill(self, xid, cid='A', qty='1', price='100', fee='0.1', **x):
        return self.send('fill', execution_id=xid, command_id=cid, qty=qty, price=price, fee=fee, **x)

    def close(self, cid, pid='A', qty='1'):
        return self.send('close', command_id=cid, position_id=pid, qty=qty)

    def credit(self, xid, amount):
        return self.send('credit', execution_id=xid, amount=amount)

    def mark(self, price, symbol='X', **x):
        return self.send('mark', symbol=symbol, price=price, **x)

    def view(self):
        return getattr(self.target, 'account', self.target).view()


def opening(cash='1000', **limits):
    return dict(account='paper-T', currency='USDT', cash=cash, limits=dict(LIMITS, **limits))


def feed(cash='1000', **limits):
    f = Feed(Account())
    f.send('open', **opening(cash, **limits))
    for s in 'XY':
        f.send('instrument', symbol=s, multiplier='1', tick='0.01', qty_step='0.1')
    return f


class Checks(unittest.TestCase):
    def state(self, f, **want):
        have = f.view()
        self.assertEqual({k: have[k] for k in want}, want)

    # R1
    def test_two_orders_one_balance(self):
        f = feed('150')
        self.assertEqual(f.order('A'), dict(outcome='accepted', risk='11.189', reserved='100.1'))
        self.state(f, free='49.9', reserved='100.1', equity='150')
        self.assertEqual(f.order('B')['reason'], 'cash')
        self.assertEqual(f.send('cancel', command_id='A')['outcome'], 'cancelling')
        self.assertEqual(f.order('C')['reason'], 'cash')        # not confirmed yet
        self.assertEqual(f.send('cancelled', command_id='A')['outcome'], 'cancelled')
        self.state(f, free='150', reserved='0')
        self.assertEqual(f.order('D')['outcome'], 'accepted')

    def test_exact_cash_boundary(self):
        self.assertEqual(feed('100.1').order()['outcome'], 'accepted')
        self.assertEqual(feed('100.09').order()['reason'], 'cash')

    # R2
    def test_partial_fills_by_hand(self):
        f = feed()
        f.order(other_cost='0.5')
        self.state(f, free='899.4', reserved='100.6', risk='11.689')
        f.fill('x1', qty='0.4', price='100', fee='0.04')
        self.state(f, free='899.4', reserved='60.56', held='40', costs='0.04', equity='999.96')
        f.fill('x2', qty='0.6', price='99', fee='0.0594')
        self.state(f, free='900.0006', reserved='0.5', held='99.4', costs='0.0994',
                   equity='999.5006', positions={'A': '1'})
        f.mark('105')
        self.state(f, equity='1005.5006', peak='1005.5006')
        f.close('c1')
        self.assertEqual(f.fill('x3', 'c1', '0.5', '104', '0.052')['result'], '2.1')
        self.state(f, free='900.0006', due='51.948', held='49.5', realized='2.1', costs='0.1514')
        f.fill('x4', 'c1', '0.5', '103', '0.0515')
        self.state(f, free='900.5006', reserved='0', held='0', due='103.3965', realized='4.1',
                   costs='0.2029', equity='1003.8971', positions={}, risk='0')
        f.credit('x3', '51.948')
        f.credit('x4', '51.4485')
        self.state(f, free='1003.8971', due='0', equity='1003.8971', max_drawdown='1.6035')

    def test_same_numbers_as_the_earlier_fixed_case(self):
        # reserve() in tools/hq13/risk.py at 85949ae3: end 20086, drawdown 70.
        f = feed('20100', order_risk='10000', total_risk='20000', drawdown='20000', day_loss='20000', exposure='30000')
        for c in 'AB':
            f.order(c, price='10000', stop='9000', fee_rate='0.0007')
        self.state(f, free='86', reserved='20014')
        self.assertEqual(f.order('C', price='10000', stop='9900', fee_rate='0.0007')['reason'], 'cash')
        f.send('cancelled', command_id='B')
        f.fill('x0', price='10000', fee='7')
        self.state(f, free='10093', equity='20093')
        f.close('r')
        f.fill('x1', 'r', '0.4', '10000', '3')
        f.fill('x1', 'r', '0.4', '10000', '3', occurred_ms=f.t)     # repeated notice
        self.state(f, due='3997', equity='20090', positions={'A': '0.6'})
        f.mark('9900')
        self.state(f, equity='20030')
        f.fill('x2', 'r', '0.6', '10000', '4')
        self.state(f, free='10093', due='9993')
        f.credit('x1', '3997')
        f.credit('x2', '5996')
        self.state(f, free='20086', equity='20086', max_drawdown='70', halted=[])

    def test_short(self):
        f = feed()
        out = f.order(side=-1, stop='110', stop_slip='1', other_cost='0')
        self.assertEqual(out, dict(outcome='accepted', risk='11.211', reserved='111.111'))
        f.fill('x1', price='102', fee='0.102')      # better price, larger position
        self.state(f, held='102', free='897.898', equity='999.898')
        f.mark('95')
        self.state(f, equity='1006.898')
        f.fill('x2', 'stop:A', price='111', fee='0.111')
        self.state(f, realized='-9', due='92.889', equity='990.787')
        f.credit('x2', '92.889')
        self.state(f, free='990.787')

    def test_margin(self):
        f = feed('100')
        self.assertEqual(f.order(margin='0.1', qty='4'), dict(outcome='accepted', risk='44.756', reserved='40.4'))
        f.fill('x1', qty='4', fee='0.4')
        self.state(f, free='59.6', held='40', equity='99.6')
        f.mark('92')        # open loss 32 leaves 27.6 for new orders, not 59.6
        self.assertEqual(f.order('C', margin='0.5', qty='0.6', price='92')['reason'], 'cash')
        self.assertEqual(f.order('D', margin='0.5', qty='0.5', price='92')['outcome'], 'accepted')
        f.fill('x2', 'stop:A', '4', '60', '0.24')
        self.state(f, realized='-160', due='-120.24', equity='-60.64')
        f.credit('x2', '-120.24')
        self.state(f, equity='-60.64')
        self.assertIn('negative_cash', f.view()['halted'])
        f = feed('100')
        f.order(margin='0.1', qty='4')
        f.fill('x1', qty='4', fee='0.4')
        f.mark('105')       # open profit 20 is not cash either
        self.assertEqual(f.order('E', margin='0.5', qty='1.3')['reason'], 'cash')

    def test_multiplier(self):
        f = feed()
        f.send('instrument', symbol='M', multiplier='0.01', tick='1', qty_step='1')
        self.assertEqual(f.order(symbol='M', qty='100')['reserved'], '100.1')
        f.fill('x1', qty='100')
        f.mark('101', 'M')
        self.state(f, equity='1000.9')

    def test_credit_is_not_cash_before_confirmation(self):
        f = feed('100.1')
        f.order()
        f.fill('x1')
        f.fill('x2', 'stop:A', price='100')
        self.state(f, free='0', due='99.9')
        self.assertEqual(f.order('B', price='90', stop='80')['reason'], 'cash')
        f.credit('x2', '99.9')
        self.assertEqual(f.order('C', price='90', stop='80')['outcome'], 'accepted')

    def test_charge_uses_planned_cost_first(self):
        f = feed()
        f.order(other_cost='2')
        f.fill('x1')
        f.send('charge', charge_id='f1', position_id='A', amount='1.5')
        self.state(f, reserved='0.5', free='897.9', costs='1.6', risk='11.689')
        f.send('charge', charge_id='f2', position_id='A', amount='-0.2')
        self.state(f, reserved='0.5', free='898.1', costs='1.4')
        self.assertEqual(f.send('charge', charge_id='f2', position_id='A', amount='-0.2')['outcome'], 'duplicate')

    # R3
    def test_drawdown_survives_recovery(self):
        nets = []
        for path in (['100'], ['95', '100']):
            f = feed()
            f.order()
            f.fill('x1')
            for p in path:
                f.mark(p)
            f.fill('x2', 'stop:A', price='100')
            nets.append((f.view()['equity'], f.view()['max_drawdown']))
        self.assertEqual(nets, [('999.8', '0.2'), ('999.8', '5.1')])

    def test_drawdown_from_peak(self):
        f = feed()
        f.order()
        f.fill('x1')
        f.mark('130')
        f.mark('110')
        self.state(f, peak='1029.9', drawdown='20', max_drawdown='20')

    # R4
    def test_drawdown_limit_boundary(self):
        for price, halted in (('80.11', []), ('80.1', ['drawdown']), ('80.09', ['drawdown'])):
            f = feed(drawdown='20')
            f.order()
            f.fill('x1')
            f.mark(price)
            self.state(f, halted=halted)

    def test_risk_boundaries(self):
        for name in ('order_risk', 'total_risk'):
            self.assertEqual(feed(**{name: '11.189'}).order()['outcome'], 'accepted')
            self.assertEqual(feed(**{name: '11.188'}).order()['reason'], name)
        self.assertEqual(feed(drawdown='11.19').order()['outcome'], 'accepted')
        self.assertEqual(feed(drawdown='11.189').order()['reason'], 'drawdown_room')
        f = feed(total_risk='22.378')
        self.assertEqual([f.order(c)['outcome'] for c in 'AB'], ['accepted'] * 2)
        f = feed(total_risk='22.377')
        self.assertEqual([f.order(c).get('reason') for c in 'AB'], [None, 'total_risk'])

    def test_open_loss_gives_no_extra_room(self):
        f = feed(total_risk='20')
        f.order()
        f.fill('x1')
        f.mark('91')
        self.assertEqual(f.order('B')['reason'], 'total_risk')
        f = feed(drawdown='21')
        f.order()
        f.fill('x1')
        f.mark('91')
        self.assertEqual(f.order('B')['reason'], 'drawdown_room')

    def test_paper_profit_can_be_lost_back(self):
        f = feed(drawdown='45')
        f.order()
        f.fill('x1')
        f.mark('130')           # stop at 89 would now give back 41.089
        self.assertEqual(f.order('B')['reason'], 'drawdown_room')

    # R5
    def test_repeat_and_substitution(self):
        f = feed()
        f.order()
        first = f.make('fill', execution_id='x1', command_id='A', qty='1', price='100', fee='0.1')
        f.target.apply(first)
        before = f.view()
        self.assertTrue(f.target.apply(first)['repeated'])
        self.assertEqual(f.target.apply(dict(first, event_id='again'))['outcome'], 'duplicate')
        self.assertEqual(f.view(), before)
        self.assertEqual(f.target.apply(dict(first, event_id='z', price='99'))['outcome'], 'conflict')
        self.state(f, held='100', halted=['execution_changed'], equity=None)

        f = feed()
        f.order()
        f.fill('x1')
        sale = f.make('fill', execution_id='x2', command_id='stop:A', qty='1', price='90', fee='0.09')
        f.target.apply(sale)
        f.credit('x2', '89.91')
        before = f.view()
        self.assertEqual(f.credit('x2', '89.91')['outcome'], 'duplicate')
        self.assertEqual(f.target.apply(dict(sale, event_id='late', received_ms=f.t))['outcome'], 'duplicate')
        self.assertEqual(f.view(), before)
        self.assertEqual(f.credit('x2', '89.92')['reason'], 'credit_changed')
        self.state(f, free='989.81', halted=['credit_changed'])

    def test_same_event_id_changed(self):
        f = feed()
        e = f.make('mark', symbol='X', price='100')
        f.target.apply(e)
        self.assertEqual(f.target.apply(dict(e, price='101'))['outcome'], 'conflict')
        self.state(f, halted=['event_changed'], equity=None)
        self.assertEqual(f.order()['reason'], 'halted')

    def test_wrong_credit(self):
        f = feed()
        f.order()
        f.fill('x1')
        f.fill('x2', 'stop:A')
        self.assertEqual(f.credit('x2', '100')['reason'], 'unexpected_credit')
        self.assertEqual(f.credit('x1', '100')['reason'], 'unexpected_credit')
        self.state(f, due='99.9', free='899.9')

    def test_contradicting_fills_are_kept(self):
        cases = {
            'worse_than_limit': dict(price='100.01'), 'fee_above_plan': dict(fee='0.11'),
            'fill_after_expiry': dict(after=1000),
        }
        for why, change in cases.items():
            f = feed()
            f.order(expires_ms=1000)
            self.assertEqual(f.fill('x1', **change)['outcome'], 'filled')
            self.state(f, positions={'A': '1'}, halted=[why])
        for why, change in dict(overfill=dict(qty='1.1'), unknown_command=dict(cid='Q'),
                                step=dict(qty='0.05')).items():
            f = feed()
            f.order()
            self.assertEqual(f.fill('x1', **change)['reason'], why)
            self.state(f, halted=[why], equity=None, positions={})
        f = feed()
        f.order()
        f.send('cancelled', command_id='A')
        f.fill('x1')
        self.state(f, positions={'A': '1'}, halted=['fill_after_cancel'], held='100')

    def test_no_reversal(self):
        f = feed()
        f.order()
        f.fill('x1')
        f.close('c1')
        f.fill('x2', 'stop:A', '0.6', '90', '0.05')
        self.assertEqual(f.fill('x3', 'c1', '1', '90')['reason'], 'overfill')
        self.state(f, positions={'A': '0.4'})
        self.assertEqual(f.close('c2', qty='0.4')['reason'], 'quantity')    # c1 still pending
        f.send('cancelled', command_id='c1')
        self.assertEqual(f.close('c3', qty='0.4')['outcome'], 'accepted')

    def test_exit_fill_above_the_request(self):
        f = feed()
        f.order()
        f.fill('x1')
        f.close('c1', qty='0.4')
        self.assertEqual(f.fill('x2', 'c1', '0.5', '100', '0.05')['reason'], 'overfill')
        self.state(f, positions={'A': '1'}, equity=None, halted=['overfill'])

    # R6
    def test_unknown_blocks_entry(self):
        for name in LIMITS:
            self.assertEqual(feed(**{name: None}).order()['reason'], 'unknown_limit_' + name)
        for name in ('qty', 'price', 'stop', 'stop_slip', 'fee_rate', 'margin', 'other_cost', 'expires_ms'):
            self.assertEqual(feed().order(**{name: None})['reason'], 'unknown_' + name)
        f = feed()
        f.order()
        f.fill('x1')
        f.mark(None)
        self.state(f, equity=None, drawdown=None, max_drawdown='0.1', drawdown_complete=False)
        self.assertEqual(f.order('B')['reason'], 'unknown_equity')
        f.mark('100')
        self.assertEqual(f.order('C')['outcome'], 'accepted')
        self.state(f, drawdown_complete=False)

    def test_unknown_fee_then_known(self):
        f = feed()
        f.order()
        f.fill('x1', fee=None)
        self.state(f, equity=None, reserved='0.1', free='899.9')
        self.assertEqual(f.order('B')['reason'], 'unknown_equity')
        f.send('cost', ref='x1', amount='0.08')
        self.state(f, equity='999.92', reserved='0', free='899.92')
        f.fill('x2', 'stop:A', fee=None)
        self.assertEqual(f.credit('x2', '100')['outcome'], 'deferred')
        f.send('cost', ref='x2', amount='0.1')
        f.credit('x2', '99.9')
        self.state(f, equity='999.82', free='999.82')
        self.assertEqual(f.send('cost', ref='x2', amount='0.1')['outcome'], 'conflict')

    def test_breach_is_seen_through_unknown_fee(self):
        f = feed(drawdown='15')
        f.order()
        f.fill('x1', fee=None)
        f.mark('85')
        self.state(f, equity=None, halted=['drawdown'], max_drawdown='15')

    def test_unknown_charge(self):
        f = feed()
        f.send('charge', charge_id='f1', position_id=None, amount=None)
        self.assertEqual(f.order()['reason'], 'unknown_equity')
        f.send('cost', ref='f1', amount='3')
        self.state(f, equity='997', max_drawdown='3')
        self.assertEqual(f.order('B')['outcome'], 'accepted')

    def test_stale_mark(self):
        f = feed()
        f.order()
        f.fill('x1')
        self.assertEqual(f.order('B', after=1000)['outcome'], 'accepted')
        self.assertEqual(f.order('C', after=1)['reason'], 'stale_mark')
        f.mark('100')
        self.assertEqual(f.order('D')['outcome'], 'accepted')
        self.assertEqual(f.mark('50', occurred_ms=5)['outcome'], 'late')
        self.state(f, equity='999.9')

    # R12
    def test_day_limit_boundary(self):
        for price, banned in (('80.11', False), ('80.1', True), ('80.09', True)):
            f = feed(day_loss='20')
            f.order()
            f.fill('x1')
            f.mark(price)
            self.state(f, day_halted=banned, halted=[])
        f.mark('100')
        self.state(f, day_halted=True, day_loss='0.1')
        self.assertEqual(f.order('B')['reason'], 'day_halted')
        self.assertEqual(f.close('c1')['outcome'], 'accepted')
        self.assertEqual(feed(day_loss='11.19').order()['outcome'], 'accepted')
        self.assertEqual(feed(day_loss='11.189').order()['reason'], 'day_room')

    # R13
    def test_day_changes_exactly_on_time(self):
        for offset in (0, 120, -300):
            f = feed(day_loss='20', day_offset_min=offset, mark_age_ms=DAY)
            f.order()
            f.fill('x1')
            f.mark('75')
            midnight = -offset * 60_000 % DAY or DAY
            f.t = midnight - 2
            self.assertEqual(f.order('B', qty='0.1')['reason'], 'day_halted')
            self.assertEqual(f.t, midnight - 1)
            self.assertEqual(f.order('C', qty='0.1')['outcome'], 'accepted')
            self.state(f, day_halted=False, day_start='974.9', day_loss='0')

    # R14
    def test_gap_over_midnight(self):
        f = feed(day_loss='20')
        f.order()
        f.fill('x1')
        f.t = DAY
        f.mark('75')
        self.state(f, day_start='999.9', day_loss='25', day_halted=True, halted=[])

    # R15
    def test_day_loss_is_from_day_start(self):
        f = feed(day_loss='20')
        f.order()
        f.fill('x1')
        f.mark('130')
        f.mark('100.1')
        self.state(f, day_loss='0', day_halted=False, max_drawdown='29.9')

    # R16
    def test_new_day_keeps_the_general_halt(self):
        f = feed(day_loss='20', drawdown='20')
        f.order()
        f.fill('x1', qty='0.8', fee='0.08')
        f.mark('70')
        self.state(f, day_halted=True, halted=['drawdown'], working={'A': ['0.2', 'cancelling']})
        f.t = DAY
        f.mark('70')
        self.state(f, day_halted=False, halted=['drawdown'])
        self.assertEqual(f.order('B')['reason'], 'halted')

    def test_day_ban_cancels_working_orders(self):
        f = feed(day_loss='20')
        f.order(qty='1')
        f.fill('x1', qty='0.8', fee='0.08')
        f.mark('70')
        self.state(f, halted=[], day_halted=True, working={'A': ['0.2', 'cancelling']})

    # R17
    def test_price_unknown_at_midnight(self):
        f = feed(day_loss='20')
        f.order()
        f.fill('x1')
        f.mark(None)
        f.t = DAY
        self.assertEqual(f.order('B')['reason'], 'unknown_equity')
        f.mark('90')
        self.state(f, day_start='999.9', day_loss='10', day_halted=False)

    def test_day_breach_through_unknown_fee(self):
        f = feed(day_loss='15')
        f.order()
        f.fill('x1', fee=None)
        f.mark('85')
        self.state(f, equity=None, day_halted=True, halted=[])

    # R18
    def test_exposure_boundary(self):
        self.assertEqual(feed(exposure='100').order()['outcome'], 'accepted')
        self.assertEqual(feed(exposure='99.99').order()['reason'], 'exposure')
        self.assertEqual(feed(exposure='100').order(margin='0.1', qty='1.1')['reason'], 'exposure')
        # Half filled at 100, half waiting at 100, then a short bounded by its stop at 51.
        for limit, why in (('151', None), ('150.99', 'exposure')):
            f = feed(exposure=limit)
            f.order()
            f.fill('x1', qty='0.5', fee='0.05')
            self.assertEqual(f.order('B', symbol='Y', side=-1, price='50', stop='51', stop_slip='0').get('reason'), why)

    # R19
    def test_growth_above_exposure_is_not_a_halt(self):
        f = feed(exposure='200')
        f.order()
        f.fill('x1')
        f.mark('110')
        self.assertEqual(f.order('B', qty='1')['reason'], 'exposure')
        self.assertEqual(f.order('C', qty='0.9')['outcome'], 'accepted')
        f.send('cancelled', command_id='C')
        f.mark('201')
        self.state(f, halted=[], day_halted=False)
        self.assertEqual(f.order('D', qty='0.1')['reason'], 'exposure')
        self.assertEqual(f.close('c1')['outcome'], 'accepted')

    # R7
    def test_halt_is_latched_and_exit_stays_open(self):
        f = feed(drawdown='20')
        f.order()
        f.fill('x1', qty='0.5', fee='0.05')
        f.order('B', symbol='Y', price='10', stop='9', stop_slip='0')
        f.mark('60')
        self.state(f, halted=['drawdown'], working={'A': ['0.5', 'cancelling'], 'B': ['1', 'cancelling']})
        f.mark('100')
        self.state(f, drawdown='0.05', halted=['drawdown'])
        self.assertEqual(f.order('C')['reason'], 'halted')
        self.assertEqual(f.close('c1', qty='0.5')['outcome'], 'accepted')
        f.fill('x2', 'c1', '0.5', '100', '0.05')
        self.state(f, positions={}, halted=['drawdown'])

    def test_closing_stops_the_rest_of_entry(self):
        f = feed()
        f.order()
        f.fill('x1', qty='0.5', fee='0.05')
        f.close('c1', qty='0.5')
        self.state(f, working={'A': ['0.5', 'cancelling']})

    def test_negative_cash_halts(self):
        f = feed('100.1')
        f.order()
        f.fill('x1')
        f.send('charge', charge_id='f1', position_id='A', amount='0.01')
        self.state(f, free='-0.01', halted=['negative_cash'])

    def test_refusals_of_terms(self):
        bad = dict(margin='1.1'), dict(stop='100'), dict(stop='101'), dict(side=-1), dict(fee_rate='1'), dict(stop='1', stop_slip='1')
        for x in bad:
            self.assertEqual(feed().order(**x)['reason'], 'terms')
        for x in dict(price='100.001'), dict(stop='90.001'), dict(qty='0.05'):
            self.assertEqual(feed().order(**x)['reason'], 'step')
        self.assertEqual(feed().order(symbol='Q')['reason'], 'unknown_instrument')
        self.assertEqual(feed().order(expires_ms=4)['reason'], 'expired')
        self.assertEqual(feed().order(expires_ms=5)['outcome'], 'accepted')
        f = feed()
        f.order()
        self.assertEqual(f.order()['reason'], 'duplicate_command')
        self.state(f, reserved='100.1', halted=[])

    def test_malformed_input_changes_nothing(self):
        f = feed()
        before = f.view()
        for x in (dict(qty=1.0), dict(qty='1e2'), dict(price='NaN'), dict(qty='-1'), dict(side=True),
                  dict(command_id='stop:A'), dict(command_id=''), dict(extra=1), dict(received_ms=1),
                  dict(occurred_ms=10**6)):
            with self.assertRaises(ValueError):
                f.order(**x)
        self.assertEqual(f.view(), before)
        self.assertEqual(f.order()['outcome'], 'accepted')


def scenario(book):
    f = Feed(book, 1)
    f.send('instrument', symbol='X', multiplier='1', tick='0.01', qty_step='0.1')
    f.order()
    f.fill('x1', qty='0.4', fee='0.04')
    f.fill('x2', qty='0.6', price='99', fee=None)
    f.send('cost', ref='x2', amount='0.05')
    f.mark('97')
    f.order('B')
    f.fill('x3', 'stop:A', price='89', fee='0.089')
    f.credit('x3', '88.911')
    return f


class Journal(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'journal.jsonl'
        first = dict(type='open', event_id='start', occurred_ms=1, received_ms=1, **opening())
        self.book = Book.create(self.path, 'demo', first)
        self.feed = scenario(self.book)
        self.data = self.path.read_bytes()
        self.rows = [json.loads(x) for x in self.data.splitlines()]

    # R8
    def test_reload_and_continue(self):
        again = Book.load(self.path, self.book.head)
        self.assertEqual(again.account.view(), self.book.account.view())
        self.assertTrue(again.apply(self.rows[-1]['event'])['repeated'])
        self.assertEqual(self.path.read_bytes(), self.data)
        Feed(again, 100).mark('98')
        self.assertEqual(len(self.path.read_bytes().splitlines()), len(self.rows) + 1)
        with self.assertRaisesRegex(ValueError, 'someone else'):
            self.book.apply(self.feed.make('mark', symbol='X', price='1'))

    def test_cut_at_every_byte(self):
        states = {r['seq']: r['state'] for r in self.rows}
        work = self.path.with_name('cut.jsonl')
        # Every byte of the last two records, then every line boundary before.
        lines = self.data.splitlines(keepends=True)
        start = len(b''.join(lines[:-2]))
        ends = [len(b''.join(lines[:n])) for n in range(1, len(lines))]
        for cut in ends + list(range(start, len(self.data))):
            piece = self.data[:cut]
            work.write_bytes(piece)
            if not piece.endswith(b'\n'):
                with self.assertRaises(TornTail):
                    Book.load(work)
            book = Book.recover(work)
            self.assertEqual(book.seq, piece.count(b'\n'))
            self.assertEqual(book.account.view(), states[book.seq])
            for torn in work.parent.glob('cut.jsonl.torn-*'):
                self.assertEqual(work.read_bytes() + torn.read_bytes(), piece)
                torn.unlink()

    def test_failed_write_stops_the_book(self):
        for wrote in (0, 10):
            book = Book.load(self.path)
            before = book.account.view()

            def fail(data):
                with self.path.open('ab') as f:
                    f.write(data[:wrote])
                raise OSError('disk')
            book._write = fail
            event = dict(type='mark', event_id=f'm{wrote}', occurred_ms=99, received_ms=99, symbol='X', price='1')
            with self.assertRaises(OSError):
                book.apply(event)
            self.assertEqual(book.account.view(), before)
            with self.assertRaisesRegex(ValueError, 'load the journal'):
                book.apply(event)
            Book.recover(self.path)
            self.assertEqual(self.path.read_bytes(), self.data)

    def test_example_file(self):
        path = Path(__file__).with_name('example.jsonl')
        if path.exists():       # absent in the copies made by mutate.py
            rows = [json.loads(x) for x in path.read_bytes().splitlines()]
            self.assertEqual(Book.load(path).account.view(), rows[-1]['state'])
            self.assertEqual(recount(rows), [])

    # R9
    def damaged(self, rows):
        self.path.write_bytes(b''.join((canon(r) + '\n').encode() for r in rows))
        with self.assertRaises(ValueError):
            Book.load(self.path)

    def test_edits_are_found(self):
        for n in range(len(self.rows)):
            for part, key in [('event', k) for k in self.rows[n]['event']] + [
                    ('state', k) for k in self.rows[n]['state']] + [('outcome', 'outcome')]:
                rows = json.loads(json.dumps(self.rows))
                rows[n][part][key] = 'changed'
                self.damaged(rows)

    def test_missing_and_moved_lines(self):
        n = len(self.rows)
        for i in range(n - 1):
            self.damaged(self.rows[:i] + self.rows[i + 1:])
            self.damaged(self.rows[:i] + [self.rows[i + 1], self.rows[i]] + self.rows[i + 2:])
            self.damaged(self.rows[:i + 1] + self.rows[i:])

    def test_rollback_needs_known_head(self):
        self.path.write_bytes(b''.join(self.data.splitlines(keepends=True)[:-1]))
        Book.load(self.path)
        with self.assertRaisesRegex(ValueError, 'known head'):
            Book.load(self.path, self.book.head)

    def test_refusals_are_recorded_and_recount_agrees(self):
        f = Feed(self.book, 100)
        f.n = 50
        f.order('Z', qty='9')
        rows = [json.loads(x) for x in self.path.read_bytes().splitlines()]
        self.assertEqual(rows[-1]['outcome'], dict(outcome='refused', reason='order_risk'))
        self.assertEqual(recount(rows), [])


def random_rows(seed):
    """A random journal without a file, for the recount."""
    r = random.Random(seed)
    f = Feed(None)
    a = Account()
    rows = []

    def go(kind, **x):
        e = f.make(kind, after=DAY // 3 if r.random() < .05 else 1, **x)
        out = a.apply(e)
        rows.append(dict(event=e, outcome=out, state=a.view()))
        return out
    limits = dict(order_risk=r.choice(['12', '30', '60']), total_risk=r.choice(['20', '60', '120']),
                  drawdown=r.choice(['25', '60', '150']), mark_age_ms=r.choice([5, 30, DAY]),
                  day_loss=r.choice(['15', '40', '500']), exposure=r.choice(['250', '99999', '99999', '99999']), day_offset_min=r.choice([0, 120, -300]))
    go('open', account='r', currency='U', cash=r.choice(['150', '300', '1000']), limits=limits)
    mult = dict(X='1', Y='0.5')
    for s in mult:
        go('instrument', symbol=s, multiplier=mult[s], tick='0.1', qty_step='0.1')
    entries, exits, fees = {}, {}, []
    price = dict(X=100, Y=60)
    for n in range(60):
        s = r.choice('XY')
        roll = r.random()
        held = rows[-1]['state']['positions']
        if roll < .2:
            side = r.choice((1, -1))
            p = price[s]
            x = dict(command_id=f'o{n}', symbol=s, side=side, qty=str(D(r.randint(1, 25)) / 10), price=str(p),
                     stop=str(p - side * r.randint(3, 12)), stop_slip=r.choice(['0', '0.5']),
                     fee_rate='0.002', margin=r.choice(['1', '0.1']), other_cost=r.choice(['0', '1']), expires_ms=10**6)
            if go('order', **x)['outcome'] == 'accepted':
                entries[x['command_id']] = [x, D(x['qty'])]
        elif roll < .45 and entries:
            k = r.choice(list(entries))
            x, left = entries[k]
            if left:
                q = D(r.randint(1, int(left * 10))) / 10
                p = D(x['price']) - x['side'] * D(r.randint(0, 5)) / 10
                fee = None if r.random() < .2 else str(q * p * D(mult[x['symbol']]) * D('0.001'))
                entries[k][1] -= q
                if go('fill', execution_id=f'f{n}', command_id=k, qty=str(q), price=str(p), fee=fee) and not fee:
                    fees.append(f'f{n}')
        elif roll < .6 and held:
            k = r.choice(list(held))
            q = D(r.randint(1, int(D(held[k]) * 10))) / 10
            fee = None if r.random() < .2 else '0.03'
            p = price[entries[k][0]['symbol']]
            out = go('fill', execution_id=f'f{n}', command_id='stop:' + k, qty=str(q), price=str(p), fee=fee)
            if fee is None:
                fees.append(f'f{n}')
            exits[f'f{n}'] = out
        elif roll < .68 and fees:
            go('cost', ref=fees.pop(), amount='0.02')
        elif roll < .76 and exits:
            k = r.choice(list(exits))
            amount = a.s.due.get(k, D('1'))
            if k in a.s.due:
                go('credit', execution_id=k, amount=format(amount, 'f'))
        elif roll < .8 and entries:
            k = r.choice(list(entries))
            if go(r.choice(['cancel', 'cancelled']), command_id=k)['outcome'] == 'cancelled' and r.random() < .9:
                entries[k][1] = D(0)    # usually no fill arrives after the confirmation
        elif roll < .84:
            go('charge', charge_id=f'h{n}', position_id=r.choice([None] + list(entries)),
               amount=r.choice(['0.4', '-0.3', '2']))
        else:
            price[s] = max(20, price[s] + r.randint(-6, 6) * r.choice([1, 1, 4]))
            go('mark', symbol=s, price=None if r.random() < .05 else str(price[s]))
    return rows


class Recount(unittest.TestCase):
    # R10
    def test_random_histories(self):
        seen = {}
        for seed in range(300):
            rows = random_rows(seed)
            self.assertEqual(recount(rows), [], seed)
            for row in rows:
                out = row['outcome']
                for k in (out['outcome'], out.get('reason'), *out.get('halt', ()), *(['day_ban'] if 'halt_day' in out else [])):
                    seen[k] = seen.get(k, 0) + 1
        # The histories must really reach these cases.
        for k in ('accepted', 'filled', 'credited', 'booked', 'drawdown', 'halted', 'cash', 'total_risk',
                  'order_risk', 'drawdown_room', 'unknown_equity', 'stale_mark', 'fill_after_cancel',
                  'day_ban', 'day_halted', 'day_room', 'exposure'):
            self.assertGreater(seen.get(k, 0), 5, k)

    def test_recount_notices_wrong_numbers(self):
        rows = random_rows(1)
        for key in ('free', 'reserved', 'held', 'due', 'realized', 'costs', 'equity', 'peak', 'max_drawdown', 'risk',
                    'day_start', 'day_loss'):
            broken = json.loads(json.dumps(rows))
            n = next(i for i in range(len(rows) - 1, -1, -1) if rows[i]['state'][key] is not None)
            broken[n]['state'][key] = str(D(broken[n]['state'][key]) + D('0.01'))
            self.assertTrue(recount(broken), key)


if __name__ == '__main__':
    unittest.main()
