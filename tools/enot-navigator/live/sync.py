"""GitHub CLI transport and last-good cache. Never handles a GitHub credential."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
from urllib.parse import quote

from live.model import REPO, SHA, FILES, pairs, main_view, resolve, outcome_path, MODES, STUDY, EXCHANGE, recommendations, enrich_event, SYLLABUS, lesson_topics
from live.git_source import GitSource
from live.git_signals import git_signals, enrich
from live.model import VIDEO, VIDEO_STAGES, video_report

class GhSource:
    def __init__(self, folder):
        self.cwd=folder
        # Use an installed program, never an executable sitting next to the download.
        self.exe=shutil.which("gh.exe" if os.name=="nt" else "gh")
        if os.name=="nt" and not self.exe:
            candidate=Path(os.getenv("ProgramFiles", r"C:\Program Files"))/"GitHub CLI"/"gh.exe"
            if candidate.is_file(): self.exe=str(candidate)
        if not self.exe: raise RuntimeError("gh_missing")
        self.pr_ok=False

    def get(self,path,raw=False,optional=False):
        accept="application/vnd.github.raw+json" if raw else "application/vnd.github+json"
        cmd=[self.exe,"api","--hostname","github.com","--method","GET","-H","Accept: "+accept,
             "repos/"+REPO+"/"+path]
        env=dict(os.environ,GH_PROMPT_DISABLED="1",GH_NO_UPDATE_NOTIFIER="1",GH_PAGER="cat",NO_COLOR="1")
        for k in ("GH_DEBUG","GH_FORCE_TTY","GH_REPO","GH_HOST"): env.pop(k,None)
        try:
            r=subprocess.run(cmd,cwd=self.cwd,env=env,stdin=subprocess.DEVNULL,timeout=22,
                capture_output=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except (OSError,subprocess.TimeoutExpired):
            raise RuntimeError("gh_access") from None
        if r.returncode:
            if optional and b"HTTP 404" in r.stderr: return None
            if b"HTTP 429" in r.stderr or b"rate limit" in r.stderr.lower(): raise RuntimeError("limit")
            raise RuntimeError("gh_access")
        try:
            return r.stdout.decode("utf-8-sig") if raw else json.loads(r.stdout)
        except ValueError:
            raise RuntimeError("gh_format") from None

    def probe(self):
        self.pr_ok=False
        try:
            obj=self.get("git/ref/heads/main")["object"]
            sha=obj["sha"]
            if obj["type"]!="commit" or not SHA.fullmatch(sha): raise KeyError
        except (KeyError,TypeError): raise RuntimeError("gh_format") from None
        try:
            prs=self.get("pulls?state=all&sort=created&direction=desc&base=main&per_page=60")
            self.pr_ok=isinstance(prs,list)
        except RuntimeError: prs=[]
        return sha, prs if self.pr_ok else []

    def read(self,sha,paths):
        if not SHA.fullmatch(sha): raise ValueError
        if len(paths)>1 and all(p.startswith(VIDEO) for p in paths):
            # Avoid a separate failing CLI call per unpublished stage.
            listing=self.get("contents/"+quote(VIDEO.rstrip("/"),safe="/")+"?ref="+sha,optional=True)
            if listing is None:return {}
            if not isinstance(listing,list):raise RuntimeError("gh_format")
            existing={f.get("path") for f in listing if isinstance(f,dict) and f.get("type")=="file"}
            paths=[p for p in paths if p in existing]
        out={}
        for path in paths:
            val=self.get("contents/"+quote(path,safe="/")+"?ref="+sha,raw=True,optional=True)
            if val is not None: out[path]=val
        return out

def write_json(path,obj):
    fd,name=tempfile.mkstemp(dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,separators=(",",":"))
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)

def read_json(path):
    try:
        if path.stat().st_size>2000000: return {}
        x=json.loads(path.read_text(encoding="utf8"))
        return x if isinstance(x,dict) else {}
    except (ValueError,OSError): return {}

class Monitor:
    def __init__(self,folder):
        self.folder=folder
        self.cache=folder/"last-good-v1.json"
        self.lock=threading.Lock()
        old=read_json(self.cache)
        self.data=None
        if old.get("schema")==1 and isinstance(old.get("checked"),int) and isinstance(old.get("view"),dict):
            view=old["view"]
            if (isinstance(view.get("sha"),str) and SHA.fullmatch(view["sha"]) and view.get("cards")
                    and all(k in view for k in ("dirs","course","log","goals","exchanges","mode"))):
                self.data=old
        self.source=None
        self.core=None
        self.tips={}
        self.reviews={}
        self.last=0
        self.error="starting"
        self.failures=0
        self.delay=0
        self.cache_error=False
        self.next_gh=0

    def _fetch(self,source):
        sha,prs=source.probe()
        if not self.core or self.core["sha"]!=sha:
            self.core=main_view(source.read(sha,FILES),sha)
            self.reviews={}
        view=dict(self.core,exchanges=[],study=[],video=[],signals=[],studySignals=[],videoSignals=[],
                  videoHistory=[],videoStages=VIDEO_STAGES,review_error=False,modes={})
        gh=isinstance(source,GhSource)
        view["mode"]=("gh" if source.pr_ok else "no-pr") if gh else "git"
        if not gh:
            try:
                signals=enrich(source,git_signals(source))
                for x in signals: view["videoSignals" if x.get("video") else "studySignals" if x.get("study") else "signals"].append(x)
            except (RuntimeError,OSError,ValueError): pass
        if MODES not in self.reviews:
            try:self.reviews[MODES]=source.read(sha,[MODES]).get(MODES,"")
            except RuntimeError:pass
        view["modes"]=recommendations(self.reviews.get(MODES,""))
        tips={}
        for study,key,hints in ((False,"exchanges","signals"),(True,"study","studySignals"),("video","video","videoSignals")):
            records=pairs(prs,study) if gh else []
            ids=[r["id"] for r in records]
            if study=="video":
                # main retains pilot reports even after PRs leave the recent window.
                ids=list(VIDEO_STAGES)
            if not records and not study:
                ids=list(dict.fromkeys([s["id"] for s in view[hints] if s["kind"]=="ACK"]+
                             [v["id"] for v in self.core["log"] if v["id"]][:1]))[:3]
            paths=[outcome_path(i,study) for i in ids if outcome_path(i,study) not in self.reviews]
            try:
                if paths:
                    docs=source.read(sha,paths)
                    self.reviews.update({p:docs.get(p,"") for p in paths})
                view[key]=resolve(records,self.reviews,sha,study)
                if study=="video":
                    current={rec["id"]:rec for rec in view[key]}
                    for code in reversed(ids):
                        if code in current:
                            report=current[code]
                        else:
                            report=video_report(code,self.reviews.get(outcome_path(code,study),""),sha)
                        if report and report["status"] in ("reviewed","blocked"):
                            view["videoHistory"].append(report)
                if not study and not records and ids:
                    fallback=resolve([dict(id=ids[0],ASK={"num":0})],self.reviews,sha)[0]
                    if fallback["status"] in ("closed","blocked"):view["recent"]=fallback
            except RuntimeError:
                view["review_error"]=True
                view[key]=[dict(i,status="unknown",url="",result="") for i in records]
            # Read only current files, pinned to the published commit. No free-form URLs.
            for item in view[key][:1]:
                for role,suffix in (("ASK",".md"),("ACK","-ответ.md")):
                    ref=item.get(role,{}).get("sha")
                    if not ref or item.get("duplicate"):continue
                    path=(VIDEO if study=="video" else STUDY if study else EXCHANGE)+item["id"]+suffix
                    try:
                        doc=self.tips.get((ref,path))
                        if doc is None:doc=source.read(ref,[path]).get(path,"")
                        tips[ref,path]=doc
                        enrich_event(item,role,doc,study)
                    except RuntimeError:view["review_error"]=True
        if view["study"]:
            ask=view["study"][0]["ASK"]
            key=(ask.get("sha"),STUDY+view["study"][0]["id"]+".md")
            if key in tips:
                if SYLLABUS not in self.reviews:
                    try:self.reviews[SYLLABUS]=source.read(sha,[SYLLABUS]).get(SYLLABUS,"")
                    except RuntimeError:pass
                ask["topics"]=lesson_topics(self.reviews.get(SYLLABUS,""),tips[key])
        self.tips=tips
        return view
    def get_live(self):
        errors=[]
        choices=[GhSource,GitSource] if time.time()>=self.next_gh else [GitSource,GhSource]
        for cls in choices:
            try:
                source=self.source if isinstance(self.source,cls) else cls(self.folder)
                value=self._fetch(source)
                self.source=source
                return value
            except RuntimeError as e:
                errors.append(str(e))
                if cls is GhSource: self.next_gh=time.time()+300
        if "limit" in errors: raise RuntimeError("limit")
        if set(errors)=={"gh_missing","git_missing"}: raise RuntimeError("missing")
        if "git_format" in errors: raise RuntimeError("git_format")
        raise RuntimeError("access")

    def snapshot(self):
        return dict(data=self.data,error=self.error,delay=self.delay,cacheError=self.cache_error)

    def check(self,force=False):
        with self.lock:
            elapsed=time.time()-self.last
            if 0<=elapsed<(5 if force else self.delay): return self.snapshot()
            if force: self.next_gh=0
            try:
                view=self.get_live()
                data=dict(schema=1,view=view,checked=int(time.time()))
                self.data=data
                self.failures=0
                self.delay=60
                self.error=""
                try:
                    write_json(self.cache,data)
                    self.cache_error=False
                except OSError: self.cache_error=True
            except Exception as exc:
                self.failures+=1
                self.delay=min(300,60*2**min(3,self.failures-1))
                self.error=str(exc) if isinstance(exc,RuntimeError) and str(exc) in (
                    "missing","access","limit","git_format") else "format"
            self.last=time.time()
            return self.snapshot()
