"""Unverified Git hints. No PR title, author, draft status or body is available."""

import re

from live.git_source import _FETCH


_DIR = "обсуждения/обмен"
_REF = re.compile(rb"([a-f0-9]{40})\trefs/(?:pull/([1-9][0-9]{0,9})/head|"
                  rb"heads/(enot-(?:hm-|video-)?ask-[A-Z0-9-]{1,48}|claude/.+))")
_COURSE_DIR = "обсуждения/обучение"
_VIDEO_DIR = "обсуждения/видеолаборатория"
_FILE = re.compile((r"(?:обсуждения/обмен|обсуждения/обучение|обсуждения/видеолаборатория)" + r"/([A-Z0-9-]{1,48})(-ответ)?\.md").encode())


def _exchange(source, sha):
    entries = source._run("ls-tree", "-r", "-z", sha, "--", _DIR, _COURSE_DIR, _VIDEO_DIR)
    files = {}
    for entry in entries.split(b"\0"):
        if entry:
            info, name = entry.split(b"\t", 1)
            mode, kind, _ = info.split()
            files[name] = mode in (b"100644", b"100755") and kind == b"blob"
    return files


def git_signals(source) -> list[dict]:
    """Compare pinned tree names only. Restrict network fetches to matching tips."""
    source._tips = {}
    main = source._main
    if not main:
        return []
    try:
        refs = source._run("ls-remote", "--refs", "origin", "refs/pull/*/head",
                           "refs/heads/enot-ask-*", "refs/heads/enot-hm-ask-*", "refs/heads/enot-video-ask-*", "refs/heads/claude/*", capabilities=True)
        pulls, branches = [], {}
        for line in refs.splitlines():
            m = _REF.fullmatch(line)
            if m:
                sha = m[1].decode("ascii")
                if m[2]:
                    pulls.append((int(m[2]), sha))
                else:
                    branches.setdefault(sha, set()).add(m[3])
        # Bound cold-start work to two batches, even with a long PR history.
        candidates = sorted((p for p in pulls if p[1] in branches and p[1] != main),
                            reverse=True)[:12]
        trees = getattr(source, "_signal_trees", {})
        active = {main} | {sha for _, sha in candidates}
        source._signal_trees = trees = {k: v for k, v in trees.items() if k in active}
        signals = []
        for start in range(0, len(candidates), 6):
            batch = candidates[start:start+6]
            needed = ({main} | {sha for _, sha in batch}) - trees.keys()
            fetch = needed - {source._loaded}
            if fetch:
                source._run(*_FETCH, "--depth=1", "origin", *sorted(fetch))
            source._loaded = main
            for sha in needed:
                trees[sha] = _exchange(source, sha)
            for num, sha in batch:
                added = trees[sha].keys() - trees[main].keys()
                if len(added) != 1:
                    continue
                path = added.pop()
                match = _FILE.fullmatch(path)
                if not match or not trees[sha][path]:
                    continue
                study = path.startswith((_COURSE_DIR+"/").encode())
                video = path.startswith((_VIDEO_DIR+"/").encode())
                if video and not re.fullmatch(rb"V0[1-9]",match[1]):continue
                if match[2]:
                    if not any(b.startswith(b"claude/") for b in branches[sha]):
                        continue
                    kind = "ACK"
                else:
                    if (b"enot-video-ask-" if video else b"enot-hm-ask-" if study else b"enot-ask-") + match[1] not in branches[sha]:
                        continue
                    kind = "ASK"
                source._tips[num] = (sha, path.decode("utf-8"))
                signals.append({"kind": kind, "id": match[1].decode("ascii"), "num": num})
                if study: signals[-1]["study"]=True
                if video: signals[-1]["video"]=True
                if len(signals) == 6:
                    return signals
        return signals
    except (RuntimeError, ValueError):
        return []

from live.model import plain

def enrich(source,signals):
    """Read only two exact exchange files identified by git_signals, never execute them."""
    snippets=getattr(source,"_snippets",{})
    cache={}
    seen=set()
    for signal in signals:
        if signal.get("video"):continue  # Use the stage title, never PR prose as a verdict.
        role=signal["kind"]
        key=role,signal.get("study",False)
        if key in seen: continue
        seen.add(key)
        try:
            sha,path=source._tips[signal["num"]]
            if (sha,path) in snippets:
                value=snippets[(sha,path)]
            else:
                doc=source._selected(sha,[path]).get(path,"").replace("\r\n","\n")
                parts=[p.strip() for p in doc.split("\n\n") if p.strip()]
                if not parts or not parts[0].startswith("# "+signal["id"]+" · "): continue
                if signal.get("study") and role=="ASK": signal["lesson"]=plain(parts[0],100)
                candidates=[p for p in parts[2:] if not p.startswith(("#","|","~~~",chr(96)*3))]
                if not candidates: continue
                value=plain(candidates[0],265)
                if role=="ASK":
                    value=re.sub(r"^Один результат на\s*—\s*","",value)
                    value=value[:1].upper()+value[1:]
            signal["text"]=value
            cache[(sha,path)]=value
        except (KeyError,RuntimeError,ValueError):
            continue
    source._snippets=cache
    return signals
