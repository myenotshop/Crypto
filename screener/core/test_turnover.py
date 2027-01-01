"""Check the loader → backtest → Trade.finish path on an in-memory delisting fixture."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

S, MONTH = 'XUSDT', '2024-01'
T, M, Q = 1704067200000, 60000, 900000
INDEX = b'<Key>klines/XUSDT/1m/XUSDT-1m-2024-01.zip</Key>'


def archive(kind, name):
    if kind.startswith('fundingRate'):
        return [[str(T), '1', '.001']]
    minutes = kind.endswith('/1m')
    size, n = (M, 1441) if minutes else (Q, 1)
    return [[str(T+i*size), '1', '2', '1', '1', '1', str(T+(i+1)*size-1), '0.49' if not i else '0', '1']
            for i in range(n)]


def run(code):
    spec = importlib.util.spec_from_file_location('candles', str(code / 'candles.py'))
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    with tempfile.TemporaryDirectory() as root, patch.object(c, 'read', return_value=INDEX), patch.object(c, 'table', side_effect=archive):
        dest = Path(root) / 'out'
        with contextlib.redirect_stdout(io.StringIO()):
            c.main(S, '15m', MONTH, MONTH, str(dest))
        raw = (dest / (S + '.json')).read_bytes()
        report = (dest / 'check.jsonl').read_bytes()
        js = """const data=require('./backtest.js').load(process.argv[1])[0];
                 const trade=require('./trade.js');
                 const a=data.rows[0][0]-900000;
                 const state={...trade.create(),pos:{t:a,entry:1,qty:1,d:1,stop:.5,target:2,risk:.5}};
                 const [e]=trade.finish(state,[[a,1,1.5,1,1.5,4],...data.rows],'15m');
                 console.log(JSON.stringify([data.rows[0][5],data.ended,e.bar,e.price]))"""
        check = json.loads(subprocess.check_output(['node', '-e', js, str(dest)], cwd=code))
        print("turnover, end, bar, price", check)
        assert check[:2] == [json.loads(raw)['rows'][0][5], T+M]
        assert check == [0.49, T+M, T, 1], check
        return raw, report


import unittest
class Delisted(unittest.TestCase):
    def test_fractional_bar_keeps_last_price(self):
        raw,_ = run(Path(__file__).resolve().parent)
        self.assertEqual(json.loads(raw)['rows'][0][5],0.49)
