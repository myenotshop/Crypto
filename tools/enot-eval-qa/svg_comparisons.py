"""Offline UI01 layout regression. Requires local Pillow and DejaVu Sans."""
import re
import sys
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET
from PIL import ImageFont

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

C = d.case
CASES = [("normal", "demo"), ("late-entry", "gap-b"),
         ("unconfirmed", "gap"), ("held-b", "demo"),
         ("late-entry", "even"), ("normal", "reverse")]


def boxes(root):
    def walk(node, dx, dy):
        transform = node.get("transform")
        if transform:
            match = re.fullmatch(r"translate\(([-.0-9]+)[ ,]+([-.0-9]+)\)", transform)
            assert match, transform
            dx += float(match[1])
            dy += float(match[2])
        if node.tag.endswith("}text"):
            x = dx + float(node.get("x"))
            y = dy + float(node.get("y"))
            bold = node.get("font-weight") == "700"
            size = int(node.get("font-size"))
            font = ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size * 4)
            text = " ".join("".join(node.itertext()).split())
            anchor = {"middle": "ms", "start": "ls", "end": "rs"}[node.get("text-anchor", "start")]
            l, t, r, b = font.getbbox(text, anchor=anchor)
            yield text, (x+l/4, y+t/4, x+r/4, y+b/4)
        for child in node:
            yield from walk(child, dx, dy)
    return list(walk(root, 0, 0))


def check(root, permission, world, baseline):
    store = d.Episodes(root / "profile")
    prepare = C.prepare
    with patch.object(C, "prepare", lambda path: prepare(path, permission)):
        name = store.new()
    with patch.object(C, "_world", return_value=C._world(world)) as provider:
        store.reveal(name)
        provider.assert_called_once()
    stamp = d.inventory(store.home)
    with patch.object(C, "_world", side_effect=AssertionError):
        pin, result, before, report = d.Episodes(store.home).read(name)
    assert stamp == d.inventory(store.home)
    folder = store.paths(name)[0] / "outcome" / "screen"
    svg = (folder / "after.svg").read_text(encoding="utf8")
    html = (folder / "after.html").read_text(encoding="utf8")
    page = ET.fromstring(svg)
    _, _, width, height = map(float, page.get("viewBox").split())
    labels = boxes(page)
    footer, = [b for t,b in labels if t.startswith("Статическая копия.")]
    outside = [t for t,(l,t0,r,b) in labels if min(l,t0)<0 or r>width or b>height]
    overlaps = [(a,b) for (a,aa),(b,bb) in combinations(labels, 2)
                if max(aa[0],bb[0]) < min(aa[2],bb[2]) and max(aa[1],bb[1]) < min(aa[3],bb[3])]
    pairs = report["single_case"]["pairs"] if report["single_case"] else []
    wanted = [f'{C.NAMES[p["left"]]} − {C.NAMES[p["right"]]} = {p["delta"]:+d}' for p in pairs]
    print(permission, world, height, "footer", footer, "pairs", len(wanted),
          "present", [svg.count(p) for p in wanted], "outside", len(outside), "overlap", overlaps[:2], flush=True)
    if permission == "normal" and world == "demo":
        assert [p["delta"] for p in pairs] == [13, 6, -7]
    for text in (svg, html):
        assert pin in text and result in text
        omitted = baseline and report["status"] == "complete"
        assert all(text.count(p) == int(not omitted) for p in wanted)
        if any(p["conditional"] for p in pairs):
            assert "при общей цене исполнения" in text
        if not omitted:
            assert "Без общего рейтинга" in text
    assert not overlaps
    if not baseline:
        assert not outside, outside
        assert footer[2] < width-20
        assert int(page.get("height")) == height


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    for permission, world in CASES:
        with TemporaryDirectory() as tmp:
            check(Path(tmp), permission, world, "--baseline" in sys.argv)
