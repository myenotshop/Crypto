"""Isolated checks of the actual offline decision screen and its external pins."""
from pathlib import Path
import subprocess
import json
from shutil import copytree
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree

import case_screen as case


class Screen(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_change_future_without_rewriting_originals(self):
        registered = []
        seed = self.root/"seed"
        with patch.object(case,"_world",side_effect=AssertionError):
            pin = case.prepare(seed)
        for world, expected in [("demo",[6,-7,0]), ("reverse",[-9,10,0]), ("gap",None)]:
            p = self.root/world
            with patch.object(case,"_world",side_effect=AssertionError):
                copytree(seed,p)
                before = case.render(p,pin)
                svg = case.poster(p,pin)
            self.assertFalse((p/"trial"/"outcome.json").exists())
            self.assertNotIn("чистыми",svg)
            self.assertNotIn("Итог счёта",before)
            registered.append((pin,before,svg))
            rc = case.reveal(p,pin,world)
            self.assertEqual(case.render(p,pin),before)
            self.assertEqual(case.poster(p,pin),svg)
            after = case.render(p,pin,rc)
            image = case.poster(p,pin,rc)
            for raw in (image,svg):
                ElementTree.fromstring(raw)
            for raw in (after,before,image,svg):
                self.assertNotIn("<script",raw)
                self.assertNotIn("https://",raw)
                self.assertIn("TEST-C#1",raw)
                self.assertIn("объём ниже порога",raw)
            if expected is None:
                self.assertIn("Итог неизвестен",after)
                self.assertIn("-7 чистыми",image)
                self.assertIn("Без общего рейтинга",image)
                self.assertNotIn("Итог счёта",after)
                continue
            _,report = case.view(p,pin,rc)
            accounts = report["shared"][0]["accounts"]
            self.assertEqual([a["net"] for a in accounts],expected)
            self.assertEqual([a["fees"] for a in accounts],[2,2,0])
            self.assertEqual([a["capital_skips"] for a in accounts],[1,0,0])
            self.assertIn("пропуск, доступно 40",after)
            for net in expected[:2]:
                self.assertIn(f"{net:+d} чистыми",image)
        self.assertEqual(registered[0],registered[1])
        self.assertEqual(registered[1],registered[2])

    def test_wrong_pin_and_tamper(self):
        p = self.root/"tamper"
        pin = case.prepare(p)
        with self.assertRaises(ValueError):
            case.reveal(p,"x","demo")
        self.assertFalse((p/"trial"/"outcome.started").exists())
        rc = case.reveal(p,pin,"demo")
        with self.assertRaises(ValueError):
            case.render(p,pin,"x")
        for f in ["minute","trial/local.json","trial/outcome.json","frozen","released","listings"]:
            path = p/f
            raw = path.read_bytes()
            path.write_bytes(raw+b" ")
            with self.assertRaises(ValueError,msg=f):
                case.render(p,pin,rc)
            path.write_bytes(raw)

    def test_cli_across_processes(self):
        p = self.root/"restart"
        def run(action,*args):
            cmd = [sys.executable,"-I","-B","-c",
                   "import sys;sys.path.insert(0,'.');import case_screen;case_screen.main()",
                   action,str(p),*args]
            proc = subprocess.run(cmd,text=True,cwd=Path(__file__).parent,
                                  capture_output=True,check=True)
            return proc.stdout.strip(),Path(json.loads(proc.stderr)["verified"])
        pin,first = run("prepare")
        rc,second = run("reveal",pin)
        for stage,args,original in [("before",[pin],first),("after",[pin,rc],second)]:
            token,fresh = run("read",*args)
            self.assertEqual(token,args[-1])
            self.assertNotEqual(original,fresh)
            for ext in (".html",".svg"):
                name = stage+ext
                self.assertFalse((p/name).exists())
                self.assertEqual((original/name).read_bytes(),(fresh/name).read_bytes())
            self.assertEqual(run("read",*args,"--check",str(fresh)),(token,fresh))
