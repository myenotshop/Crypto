"""Offline exports for one immutable, single-writer synthetic journal.

The trust anchor is the pair of externally retained receipts, never the export
directory, its name, or its manifest. A successful read always has a new path.
"""
import json
from pathlib import Path
from tempfile import mkdtemp, TemporaryDirectory

from costs import require
import trial


def bundle(screen, digest, disclosure):
    files = {}
    stages = [("before", None)]
    if disclosure is not None:
        stages.append(("after", disclosure))
    for stage, result in stages:
        for ext in ("html","svg"):
            files[stage+"."+ext] = screen(ext,result).encode("utf-8")
    manifest = dict(version=1, decision=digest, outcome=disclosure,
                    files={name:trial.digest(raw) for name,raw in files.items()})
    files["receipts.json"] = (json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
    return files


def check(folder, expected):
    """Compare both views with a fresh render, including other-stage files."""
    require(not folder.is_symlink() and folder.is_dir() and
            {p.name for p in folder.iterdir()} == set(expected), "Wrong export set")
    for name,raw in expected.items():
        p = folder/name
        require(not p.is_symlink() and p.is_file() and p.read_bytes()==raw,
                "Changed export "+name)


def publish(parent, expected, digest, disclosure):
    # A fresh parent keeps an existing export out of the publication path.
    # Nothing in the source directory is opened as a generated view.
    key = "before" if disclosure is None else disclosure[:12]
    outer = Path(mkdtemp(prefix=f"enot-{digest[:12]}-{key}-",dir=parent))
    target = outer/"view"
    try:
        with TemporaryDirectory(dir=outer,prefix=".partial-") as tmp:
            stage = Path(tmp)/"view"
            stage.mkdir()
            for name,raw in expected.items():
                trial.persist(stage/name,raw)
            check(stage,expected)
            stage.rename(target)
        return target
    except BaseException:
        # Only discard our own empty container. Never delete earlier exports.
        try:
            outer.rmdir()
        except OSError:
            pass
        raise
