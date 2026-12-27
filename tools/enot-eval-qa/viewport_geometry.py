"""Offline checks for the fixed M1 example. CSS geometry model, not a browser."""
from hashlib import sha256
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

WIDTHS = (320, 360, 760, 761, 1105, 1106, 1120)
CURRENT = "--baseline" not in sys.argv


def check(text, after, pin, result, gap):
    assert '<meta name="viewport" content="width=device-width,initial-scale=1">' in text
    style, = re.findall(r"<style>(.*?)</style>", text, re.S)
    assert style.startswith(d.case.STYLE)
    assert "overflow-wrap:anywhere" in style
    assert "main{max-width:1120px;margin:auto;padding:22px}" in style
    assert "header,article,section{padding:16px 20px;" in style
    assert "border:1px solid" in style and "box-sizing:border-box" in style
    assert "grid-template-columns:repeat(3,1fr);gap:12px" in style
    assert "@media(max-width:760px)" in style and "main{padding:10px}" in style
    codes = re.findall("[0-9a-f]{64}", text.split("<footer>")[1])
    assert codes == ([pin, result] if after else [])
    assert "Один случай не доказывает прибыльность." in text
    assert "Уровни описывают план" in text and "Комиссия списывается" in text
    charts = re.findall(r"<svg .*?</svg>", text, re.S)
    assert len(charts) == 3
    for chart in charts:
        svg = ET.fromstring(chart)
        assert svg.get("viewBox").split()[2] == "304"
        for kind, size in (("time", "12"), ("price", "15")):
            labels = svg.findall(f".//text[@class='{kind}']")
            assert len(labels) == 4 and all(n.get("font-size")==size for n in labels)

    joined = re.findall(r"[^>]<small>Вход ", text)
    if gap and after:
        assert len(joined) == (0 if CURRENT else 2)
    if CURRENT:
        assert "main{container-type:inline-size}" in style
        assert "article svg{max-width:456px;margin-inline:auto}" in style
        assert ".grid{grid-template-columns:minmax(0,1fr);gap:0}" in style
        assert "@container (min-width:1062px){.grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}}" in style
        assert "@media(max-width:380px){main{padding:4px}article{padding-inline:6px}article svg .time{font-size:13px}}" in style
        assert not joined
    else:
        assert style == d.case.STYLE
    for gutter in (0, 15):
        sizes = []
        for w in range(320, 1601):
            padding = 4 if CURRENT and w <= 380 else 10 if w <= 760 else 22
            inner = min(w-gutter, 1120) - 2*padding
            wide = inner >= 1062 if CURRENT else w > 760
            card = (inner-24)/3 if wide else inner
            narrow = CURRENT and w <= 380
            plot = card - (14 if narrow else 42)
            scale = (min(456, plot) if CURRENT else plot)/304
            seconds = (13 if narrow else 12)*scale
            if CURRENT:
                assert 12 <= seconds <= 18 and 15*scale >= 12
            if w in WIDTHS:
                sizes.append(round(seconds, 2))
        print("gutter", gutter, sizes, "codes", len(codes), "joined", len(joined))


def run(home, mode, world):
    store = d.Episodes(home)
    c = d.case
    prepare = c.prepare
    with patch.object(c, "prepare", lambda path: prepare(path, mode)):
        name = store.new()
    with patch.object(c, "_world", return_value=c._world(world)):
        store.reveal(name)
    folder = store.paths(name)[0]
    stamp = d.inventory(home)
    with patch.object(c, "_world", side_effect=AssertionError):
        pin, result = d.Episodes(home).read(name)[:2]
    assert stamp == d.inventory(home)
    for stage in ("before", "after"):
        data = (folder / "outcome" / "screen" / (stage + ".html")).read_bytes()
        if stage == "before":
            assert data == (folder / "plan" / "screen" / "before.html").read_bytes()
        print(mode, world, stage, sha256(data).hexdigest())
        check(data.decode(), stage == "after", pin, result, world == "gap-b")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    print("widths", WIDTHS)
    for mode, world in (("normal", "demo"), ("late-entry", "gap-b")):
        with TemporaryDirectory() as tmp:
            run(Path(tmp)/"profile", mode, world)

