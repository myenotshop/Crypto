"""R11. Break account.py on purpose, one place at a time. Every break must fail a test.

Works in temporary copies. Usage: python3 mutate.py
"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).parent
BREAKS = [
    ('pending debit spent twice', 'min(lost, ZERO) + debits', 'min(lost, ZERO)'),
    ('offset against incoming credits', 'sum((v for v in self.due.values() if v < 0), ZERO)', 'min(self.owed, ZERO)'),
    ('late cost loses owner', 'self._pay(s, ref, s.charge_positions[ref],', 'self._pay(s, ref, None,'),
    ('charge owner ignored', "and s.charge_positions[key] == e['position_id']", 'and True'),
    ('second tear cannot recover', 'except FileExistsError:', 'except FileExistsError:\n                    raise'),
    ('second order ignores the reserve', 'if new.reserve > s.available():', 'if new.reserve > s.cash:'),
    ('cash check removed', 'if new.reserve > s.available():', 'if False:'),
    ('cash boundary', 'if new.reserve > s.available():', 'if new.reserve >= s.available():'),
    ('reserve without fee', 'cash = self.working * self.mult * bound * self.margin + self.expected_fee(self.working)',
     'cash = self.working * self.mult * bound * self.margin'),
    ('short reserve by limit price', 'bound = self.price if self.side == 1 else self.stop_exec\n        cash',
     'bound = self.price\n        cash'),
    ('reserve released on request', "if self.status in ('open', 'cancelling')", "if self.status == 'open'"),
    ('other cost not reserved', '(ZERO if self.done else self.other)', 'ZERO'),
    ('exit fee missing from risk', 'self.rate * (price + self.stop_exec))', 'self.rate * price)'),
    ('slippage ignored', 'num(e[\'stop\'], 0, True) - self.side * num(e[\'stop_slip\'], 0)', "num(e['stop'], 0, True)"),
    ('slippage wrong side', "- self.side * num(e['stop_slip'], 0)", "+ self.side * num(e['stop_slip'], 0)"),
    ('multiplier lost in result', 'total += sum((e.side * (mark - p) * q for q, p in e.lots), ZERO) * e.mult',
     'total += sum((e.side * (mark - p) * q for q, p in e.lots), ZERO)'),
    ('open loss frees total risk', 'sum((x.risk for x in active), new.risk)',
     'sum((x.to_stop(s.marks[x.symbol][1]) for x in active), new.risk)'),
    ('order risk boundary', "new.risk > s.limits['order_risk']", "new.risk >= s.limits['order_risk']"),
    ('order risk ignored', "if new.risk > s.limits['order_risk']:", 'if False:'),
    ('total risk boundary', "new.risk) > s.limits['total_risk']", "new.risk) >= s.limits['total_risk']"),
    ('drawdown room ignored', "if s.peak - worst >= s.limits['drawdown']:", 'if False:'),
    ('drawdown room boundary', "if s.peak - worst >= s.limits['drawdown']:", "if s.peak - worst > s.limits['drawdown']:"),
    ('room from start, not peak', 'if s.peak - worst >=', 'if s.initial - worst >='),
    ('drawdown boundary', 'fall >= limit', 'fall > limit'),
    ('no halt at the limit', 'if limit is not None and fall >= limit:', 'if False:'),
    ('drawdown from start, not peak', 'fall = s.peak - top', 'fall = s.initial - top'),
    ('peak never rises', 's.peak = max(s.peak, equity)', 'pass'),
    ('max drawdown forgets', 's.max_dd = max(s.max_dd, fall)', 's.max_dd = fall'),
    ('halt ignored by orders', "        if s.halted:\n            return 'halted', None\n", ''),
    ('halt leaves orders working', "        Account._stop_entries(s)\n",
     ''),
    ('halt blocks exits', "        if entry is None or not entry.lots:", "        if s.halted or entry is None or not entry.lots:"),
    ('negative cash allowed', 'if s.free < 0:', 'if False:'),
    ('unknown fee taken as zero', 'return None if self.unknown_fee else self.ceiling()', 'return self.ceiling()'),
    ('unknown charge taken as zero', 'or any(v is None for v in self.charges.values())', ''),
    ('lost price hidden', "s.marks[e['symbol']] = e['occurred_ms'], price\n        return", "s.marks[e['symbol']] = e['occurred_ms'], price or s.marks[e['symbol']][1]\n        return"),
    ('unknown limit skipped', "            if s.limits[k] is None:\n                return 'unknown_limit_' + k, None",
     "            if s.limits[k] is None:\n                s.limits[k] = D(10**9)"),
    ('breach behind unknown fee', 'if top is not None:', 'if equity is not None:'),
    ('old price accepted', "if e['occurred_ms'] < s.marks[e['symbol']][0]:", 'if False:'),
    ('stale price accepted', "s.limits['mark_age_ms']:", '10**12:'),
    ('sale proceeds spent early', 's.cash -= back * entry.margin\n', 's.cash += result\n'),
    ('repeated fill booked again', "            if s.fills[key] == fact:\n                return dict(outcome='duplicate')\n            return self._conflict(s, e, 'execution_changed')", '            pass'),
    ('changed fill treated as repeat', 'if s.fills[key] == fact:', 'if True:'),
    ('changed credit treated as repeat', 'if s.credited[key] == amount', 'if True'),
    ('credit of any amount', 'if key not in s.due or s.due[key] != amount:', 'if key not in s.due:'),
    ('changed event treated as repeat', 'if old and old[0] == body:', 'if old:'),
    ('overfill of entry', 'if qty > x.left:', 'if False:'),
    ('overfill of exit', "if qty > entry.held_qty or (c['left'] is not None and qty > c['left']):", 'if qty > entry.held_qty:'),
    ('newest lot sold first', "lot = entry.lots[0]", "lot = entry.lots[-1]"),
    ('entry fee lost', "                s.cash -= fee\n                s.costs += fee\n", '                pass\n'),
    ('exit fee lost', 's.due[key] = back * entry.margin + result - (fee or ZERO)', 's.due[key] = back * entry.margin + result'),
    ('fill worse than limit hidden', "'worse_than_limit' if x.side * (price - x.price) > 0 else", ''),
    ('fee above plan hidden', "'fee_above_plan' if fee is not None and fee > qty * price * x.mult * x.rate\n                     else None", 'None'),
    ('late fill hidden', "'fill_after_expiry' if e['occurred_ms'] >= x.expires else", ''),
    ('expiry boundary', "if e['received_ms'] >= new.expires:", "if e['received_ms'] > new.expires:"),
    ('close beyond position', 'qty + pending > entry.held_qty', 'qty > entry.held_qty'),
    ('entry goes on while closing', "        if entry.status == 'open' and entry.left:\n            entry.status = 'cancelling'\n", ''),
    ('day limit boundary', 's.day_base() - top >= limit', 's.day_base() - top > limit'),
    ('day limit ignored', 'if limit is not None and s.day is not None and s.day_base() - top >= limit:', 'if False:'),
    ('day ban ignored by orders', "        if s.day_halted:\n            return 'day_halted', None\n", ''),
    ('day room ignored', "if s.day_base() - worst >= s.limits['day_loss']:", 'if False:'),
    ('day room boundary', "if s.day_base() - worst >= s.limits['day_loss']:", "if s.day_base() - worst > s.limits['day_loss']:"),
    ('day offset ignored', 'self.clock + offset * 60_000', 'self.clock'),
    ('day offset reversed', 'self.clock + offset * 60_000', 'self.clock - offset * 60_000'),
    ('day ban never ends', 'self.day, self.day_start, self.day_halted = day, None, False', 'self.day, self.day_start = day, None'),
    ('day start never moves', 'self.day, self.day_start, self.day_halted = day, None, False', 'self.day, self.day_halted = day, False'),
    ('new day lifts the general halt', 'self.day, self.day_start, self.day_halted = day, None, False', 'self.day, self.day_start, self.day_halted, self.halted = day, None, False, []'),
    ('midnight gap lost', 'equity if s.last_equity is None else max(s.last_equity, equity)', 'equity'),
    ('day ban leaves orders working', "s.day_halted = True\n                self._stop_entries(s)", 's.day_halted = True'),
    ('order decided by yesterday', '                if s.limits is not None:\n                    s.roll_day()\n', ''),
    ('open loss still spendable', 'return self.free + min(lost, ZERO)', 'return self.free'),
    ('open profit spendable', 'return self.free + min(lost, ZERO)', 'return self.free + lost'),
    ('margin released in full', 's.due[key] = back * entry.margin + result', 's.due[key] = back + result'),
    ('margin above one', ' or new.margin > 1', ''),
    ('size limit ignored', "new.size(None)) > s.limits['exposure']:", 'new.size(None)) > 10**15:'),
    ('size boundary', "new.size(None)) > s.limits['exposure']", "new.size(None)) >= s.limits['exposure']"),
    ('size without waiting orders', 'self.mult * (self.working * bound + (self', 'self.mult * ((self.qty if not self.lots else ZERO) * bound + (self'),
    ('size counted as margin', 'return self.mult * (self.working * bound', 'return self.margin * self.mult * (self.working * bound'),
    ('short reduces size', 'return self.mult * (self.working * bound', 'return self.side * self.mult * (self.working * bound'),
    ('inexact arithmetic', 'EXACT = Context(prec=200, traps=[Inexact, InvalidOperation])', 'EXACT = Context(prec=5)'),
    ('float accepted', "need(type(x) is str and NUMBER.fullmatch(x), 'amount must be decimal text')\n    x = D(x)", 'x = D(str(x))'),
    ('stored result not compared', 'need(canon(row) == canon(book._line(', 'need(True or canon(row) == canon(book._line('),
    ('torn line accepted', "if not data.endswith(b'\\n'):", 'if not data:'),
    ('second writer unnoticed', 'need(self.path.stat().st_size == self.size,', 'need(True,'),
    ('book goes on after a failed write', 'self.broken = True      #', 'self.broken = False     #'),
    ('head not compared', 'need(expect_head in (None, book.head),', 'need(True,'),
]


def attempt(job):
    name, old, new = job
    source = (HERE / 'account.py').read_text(encoding='utf-8')
    if old is not None:
        if source.count(old) != 1:
            return name, f'found {source.count(old)} places'
        source = source.replace(old, new)
    with tempfile.TemporaryDirectory() as folder:
        for x in ('audit.py', 'test_account.py', 'test_hq19.py'):
            shutil.copy(HERE / x, folder)
        (Path(folder) / 'account.py').write_text(source, encoding='utf-8')
        run = subprocess.run([sys.executable, '-B', '-m', 'unittest', '-f'], cwd=folder,
                             capture_output=True, text=True, timeout=120)
    return name, 'passed' if run.returncode == 0 else 'failed'


if __name__ == '__main__':
    # Without this control "every break is caught" would mean nothing.
    if attempt(('unchanged', None, None))[1] != 'passed':
        sys.exit('The unchanged code fails its tests: nothing measured')
    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        results = list(pool.map(attempt, BREAKS))
    missed = [r for r in results if r[1] != 'failed']
    print(f'unchanged: passed. Breaks: {len(BREAKS)}, caught: {len(BREAKS) - len(missed)}')
    for name, what in missed:
        print('NOT CAUGHT', name, what)
    sys.exit(bool(missed))
