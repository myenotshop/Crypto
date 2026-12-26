"""Availability is the last required witness, not the last delivery."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree as ET

import case_screen as c


class Clock(TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)

    def sample(self,name,delays,expected,mark=100,kind="trade",duplicate=False):
        path = self.root/name
        original,encode = c.volume_scan.select,c.as_bytes
        def select(rule,sid,at,names,rows):
            for symbol,delta in delays.items():
                event = [r for r in rows if r["symbol"]==symbol and r["kind"]==kind][-1]
                if duplicate:
                    rows.append(dict(event,got_ms=c.T+delta))
                else:
                    event["got_ms"] = c.T+delta
            return original(rule,sid,at,names,sorted(rows,key=lambda r:r["got_ms"]))
        def feed(value):
            if type(value) is list and value and type(value[0]) is dict and value[0].get("kind")=="mark":
                value = [dict(value[0],got_ms=c.D+mark)]+value[1:]
            return encode(value)
        with patch.object(c.volume_scan,"select",select),patch.object(c,"as_bytes",feed):
            if expected is None:
                with self.assertRaisesRegex(ValueError,"Unverified listing coverage|Fixture selection changed|Unresolved selection"):
                    c.prepare(path)
                self.assertFalse((path/"frozen").exists())
                return
            pin = c.prepare(path)
        rc = c.reveal(path,pin,"demo")
        out = c.export(path,pin,rc)
        for stage in ("before","after"):
            for ext in ("svg","html"):
                raw = (out/(stage+"."+ext)).read_text()
                if ext=="svg":
                    ET.fromstring(raw)
                self.assertEqual(re.findall(r"подтверждён за (\d+) мс до решения",raw),[str(expected)])
                self.assertIn(f"Полнота списка подтверждена через {mark} мс после решения",raw)

    def test_each_contributor(self):
        for kind in ("trade","count"):
            for symbol in (c.A,c.B,c.C):
                for delay,expected in ((900,600),(1000,500),(1001,None)):
                    with self.subTest(kind=kind,symbol=symbol,delay=delay):
                        self.sample(symbol+kind+str(delay),{symbol:delay},expected,kind=kind)

    def test_first_delivery_and_slowest_symbol(self):
        self.sample("original",{},1490)
        self.sample("duplicates",{c.C:900},1490,duplicate=True)
        self.sample("split",{c.A:500,c.C:900},600)
        self.sample("same",dict.fromkeys((c.A,c.B,c.C),900),600)

    def test_listing_deadline(self):
        for time in (400,500,501):
            self.sample(str(time),{},1490 if time<=500 else None,mark=time)

    def test_mark_before_its_sequence(self):
        # The first mark alone cannot establish a complete roster.
        encode = c.as_bytes
        def feed(v):
            if type(v) is list and v and type(v[0]) is dict and v[0].get("kind")=="mark":
                change = dict(kind="stop_exit",source=c.SOURCE,uid=c.A,seq=1,
                              effective_ms=c.D,got_ms=c.D+400)
                v = [dict(v[0],last=1),change,dict(change,got_ms=c.D+480),dict(v[1],last=1)]
            return encode(v)
        path = self.root/"late"
        with patch.object(c,"as_bytes",feed):
            pin = c.prepare(path)
        for f in c.render,c.poster:
            self.assertIn("Полнота списка подтверждена через 400 мс после решения",f(path,pin))

    def test_roster_relative_to_decision(self):
        for offset,expected in ((-5,"за 5 мс до решения"),(0,"в момент решения"),(1,"через 1 мс после решения")):
            self.assertTrue(c._timing(dict(proof_times=(c.T,c.D+offset))).endswith(expected+"."))
