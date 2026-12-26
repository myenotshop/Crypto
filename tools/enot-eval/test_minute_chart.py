"""Exercise the frozen proof, including an excluded instrument, in both views."""
from copy import deepcopy
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree as ET

import case_screen as c
import minute_chart as chart


def build(root,symbol,variant):
    original = c.volume_scan.select
    def select(rule,sid,at,names,feed):
        data = deepcopy(feed)
        trades = [m for m in data if m["symbol"]==symbol and m["kind"]=="trade"]
        rest = [m for m in data if m not in trades]
        count = next(m for m in rest if m["kind"]=="count" and m["symbol"]==symbol)
        if variant in ("dup","late","conflict"):
            row = dict(trades[1],got_ms=at+(variant=="late"))
            if variant=="conflict":
                row["price"] += 1
            trades.append(row)
        elif variant=="adjacent":
            for r in trades:
                r["seq"] += 1
            trades += [dict(trades[0],seq=1,event_ms=c.T-60001,price=40),
                       dict(trades[0],seq=6,event_ms=c.T,got_ms=c.T+1,price=90)]
        elif variant.startswith("tie"):
            trades[2]["event_ms"] = trades[1]["event_ms"]
            if variant=="tie-reverse":
                trades[1]["got_ms"] = trades[2]["got_ms"]+1
                trades.reverse()
        elif variant=="five":
            trades.append(dict(trades[-1],seq=5,event_ms=c.T-1,got_ms=c.T,price=21))
            count["count"]=5
        elif variant=="empty":
            trades.clear()
            count["count"]=0
        elif variant=="missing":
            trades.pop()
        elif variant=="reversal":
            trades[1]["event_ms"]=trades[0]["event_ms"]-1
        elif variant=="shuffle":
            trades.reverse()
        return original(rule,sid,at,names,rest+trades)
    with patch.object(c.volume_scan,"select",select):
        return c.prepare(root)


def read_chart(document,symbol):
    raw = re.search(f'<g data-symbol="{re.escape(symbol)}".*?</g>',document,re.S)[0]
    node = ET.fromstring(raw)
    if node.attrib["data-count"]=="0":
        assert node.find("polyline") is None and "сделок нет" in raw
        return [],[],[],[]
    poly = [tuple(map(float,p.split(","))) for p in node.find("polyline").get("points").split()]
    dots = node.findall("circle")
    assert poly==[(float(d.get("cx")),float(d.get("cy"))) for d in dots]
    prices = [int(x.text) for x in node.findall('text[@class="price"]')]
    assert len(prices)==len(dots)==len(node.findall('text[@class="time"]'))
    return (prices,[int(d.get("data-seq")) for d in dots],
            [int(d.get("data-ms")) for d in dots],poly)


class Minute(TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)

    def test_visible_series(self):
        for symbol,normal in [(c.A,[55,58,57,60]),(c.C,[24,25,25,24])]:
            variants = ["plain","dup","late","adjacent","tie","tie-reverse","shuffle"]
            if symbol==c.C:
                variants += ["five","empty"]
            for v in variants:
                with self.subTest(symbol=symbol,variant=v):
                    root = self.root/(symbol+v)
                    pin = build(root,symbol,v)
                    prices = [] if v=="empty" else normal+([21] if v=="five" else [])
                    start = 2 if v=="adjacent" else 1
                    times = [0,15000,15000 if v.startswith("tie") else 30000,45000,59999][:len(prices)]
                    html = c.render(root,pin)
                    svg = c.poster(root,pin)
                    ET.fromstring(svg)
                    got = read_chart(html,symbol)
                    self.assertEqual(got,read_chart(svg,symbol))
                    self.assertEqual(got[:3],(prices,list(range(start,start+len(prices))),times))
                    self.assertIn("Оборот "+str(sum(prices))+"<",svg)
                    for (x,y),ms,price in zip(got[3],times,prices,strict=True):
                        self.assertAlmostEqual(x,8+288*ms/60000,places=4)
                        self.assertAlmostEqual(y,44-36*(price-min(prices))/(max(prices)-min(prices)),places=2)
                    self.assertNotIn("шагом 15",html+svg)
                    if v in ("empty","tie-reverse","adjacent","five"):
                        rc = c.reveal(root,pin,"demo")
                        path = c.export(root,pin,rc)
                        for ext in ("html","svg"):
                            self.assertEqual(got,read_chart((path/("after."+ext)).read_text(),symbol))

    def test_invalid_evidence(self):
        for s in (c.A,c.C):
            for v in ("conflict","missing","reversal"):
                p = self.root/(s+v)
                with self.assertRaises(ValueError):
                    build(p,s,v)
                self.assertFalse((p/"frozen").exists())

    def test_dense_and_flat(self):
        for n in (1,5,6,11,100):
            data = [(900,i,33,2) for i in range(n)]
            node = ET.fromstring(chart.drawing(c.A,data))
            labels = node.findall('text[@class="price"]')
            self.assertEqual(len(labels),n)
            self.assertEqual(len({(x.get("x"),x.get("y")) for x in labels}),n)
            for x in node.findall("text"):
                self.assertTrue(0<float(x.get("x"))<304)
                self.assertTrue(0<float(x.get("y"))<chart.height(data))

    def test_no_mismatch(self):
        with self.assertRaisesRegex(ValueError,"Chart does not match"):
            chart.series(c.M.rule,c.M.at_ms,{c.C:dict(status="complete",value=8,count=0)},
                         [c.count(0,rule=c.M.rule,symbol=c.C)])
