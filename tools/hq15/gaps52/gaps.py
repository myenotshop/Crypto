"""Conservative, local evidence log. No LLM, downloads, model updates or SRT writer."""
import hashlib, json, re, sqlite3
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path


def sha(b):
    return hashlib.sha256(b).hexdigest()

def wire(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',',':'),allow_nan=False)

def digest(x):
    return sha(wire(x).encode())

MARK = re.compile(r'\[\s*(?:\?|нерозбірливо|неразборчиво|inaudible|пропуск)\s*\]|<unk>|\?{3,}|\[\.\.\.\]',re.I)
WORD = re.compile(r"\w+(?:[’'ʼ-]\w+)*|□",re.UNICODE)
def tokens(s):
    return WORD.findall(MARK.sub(' □ ',s))

def parse(raw):
    """Retain the actual number and timestamp. Never time-align by row order."""
    rows={}
    stamp=r'(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})'
    def ms(g):return sum(int(i)*x for i,x in zip(g,(3600000,60000,1000,1)))
    prev=-1
    for part in re.split(r'\n{2,}',raw.decode('utf-8-sig').replace('\r\n','\n').strip()):
        n,t,s=part.split('\n',2)
        m=re.fullmatch(stamp+r' +--> +'+stamp,t)
        if not m or not n.isdecimal() or not s.strip() or '-->' in s:raise ValueError('invalid SRT')
        a,b=ms(m.groups()[:4]),ms(m.groups()[4:])
        if int(n)!=len(rows)+1 or a<prev or b<=a:raise ValueError('invalid order or timing')
        rows[int(n)]={'start_ms':a,'end_ms':b,'text':s}
        prev=a
    return rows

def reference_index(rows, excluded):
    # Both neighbours must match within a single other cue. No supplied hypotheses as input.
    table=defaultdict(list)
    for i,r in rows.items():
        if i in excluded or MARK.search(r['text']) or '?' in r['text']:continue
        words=tokens(r['text'])
        for a,x,b in zip(words,words[1:],words[2:]):
            table[a.casefold(),b.casefold()].append((i,x))
    return table

def alternatives(s,index):
    ts=tokens(s)
    guesses=[]
    for k,x in enumerate(ts):
        if x!='□' or not 0<k<len(ts)-1:continue
        support=defaultdict(list)
        for i,spelling in index.get((ts[k-1].casefold(),ts[k+1].casefold()),[]):
            support[spelling].append(i)
        for word,ids in sorted(support.items()):
            guesses.append(dict(kind='hypothesis',token=k,word=word,cues=sorted(set(ids))))
    return guesses

def observe(rows, scope, *, other=None, reports=None):
    """Return observations, never a merged transcript. Other is an optional second ASR.
    Reports map cue IDs to lists of signal names from the editor, e.g. speech in a pause.
    They are signals only; no 'confirmed' field is accepted from the caller.
    """
    reports=reports or {}
    scope=set(scope)
    if not scope or not scope<=rows.keys() or not reports.keys()<=scope:raise ValueError('scope')
    problems=defaultdict(list)
    slots={}
    # Local repeated constructions identify possible transcription errors.
    # A rare middle word alone is NOT an error. Flag only a near spelling
    # with two distinct witnesses; keep all other readings as alternatives.
    witnesses=reference_index(rows,set(reports))

    def notice(i,kind,**metadata):
        problems[i].append(dict(kind=kind,**metadata))
    aligned=defaultdict(list)
    if other is not None:
        for r in other.values():aligned[r['start_ms'],r['end_ms']].append(r['text'])
    for i in sorted(scope):
        r=rows[i];s=r['text']
        if MARK.search(s):notice(i,'unclear')
        elif '?' not in s:
            w=tokens(s)
            for k in range(1,len(w)-1):
                middle=w[k].casefold()
                if len(middle)<4:continue
                options=witnesses.get((w[k-1].casefold(),w[k+1].casefold()),[])
                by_word=defaultdict(set)
                for j,x in options:
                    if j!=i:by_word[x.casefold()].add(j)
                if middle not in by_word and any(len(ids)>=2 and len(v)==len(middle)
                   and v[:2]==middle[:2] and SequenceMatcher(None,v,middle).ratio()>=0.70 for v,ids in by_word.items()):
                    slots.setdefault(i,[]).append(k)
                    notice(i,'similar_word',token=k)

        if '?' in MARK.sub('',s):notice(i,'question')
        if re.fullmatch(r'\s*(так|да|ні|нет|ага|yes|no)[.!…\s]*',s,re.I):
            notice(i,'answer_without_proven_link')
        if other is not None:
            pair=aligned[r['start_ms'],r['end_ms']]
            if len(pair)!=1:notice(i,'unmatched_timing')
            elif s!=pair[0]:notice(i,'asr_disagreement',alternate=pair[0])
        for flag in reports.get(i,[]):
            if flag not in ('speech_without_text','silent_mark','audio_review','term_conflict',
                            'rule_conflict','needs_context','missing_answer'):
                raise ValueError('unknown review signal')
            notice(i,flag)
    index=reference_index(rows,set(problems))
    out={}
    for i,signals in problems.items():
        guesses=alternatives(rows[i]['text'],index)
        for k in slots.get(i,[]):
            ts=tokens(rows[i]['text']);ts[k]='□'
            guesses.extend(alternatives(' '.join(ts),index))
        state='unresolved'
        if guesses:state='hypothesis'
        if (any(x['kind'] in ('rule_conflict','term_conflict','asr_disagreement') for x in signals)
            or len({g['word'].casefold() for g in guesses})>1):state='conflict'
        # Do not generate answers to questions or fill short isolated replies.
        if any(x['kind'] in ('question','answer_without_proven_link') for x in signals):
            guesses=[];state='unresolved' if state=='hypothesis' else state
        refs={j for g in guesses for j in g['cues']}
        refs.update(j for j in (i-1,i+1) if j in rows)
        question_refs=[]
        if any(x['kind']=='answer_without_proven_link' for x in signals):
            question_refs=[j for j in range(max(1,i-5),i) if '?' in MARK.sub('',rows[j]['text'])]
            refs.update(question_refs)
        out[i]=dict(cue=i,speaker='unknown',allow_no_match=True,may_hide_negation=bool(MARK.search(rows[i]['text'])),
                    possible_questions=question_refs,confirmed_question=None,can_teach=False,start_ms=rows[i]['start_ms'],end_ms=rows[i]['end_ms'],
                    original=rows[i]['text'],signals=signals,state=state,guesses=guesses,
                    supports={str(j):digest(rows[j]) for j in sorted(refs)})
    return out

class Memory:
    """Append-only revisions, durable per lesson and scope. The log has no author-quote export."""
    def __init__(self,path):
        self.db=sqlite3.connect(Path(path),timeout=10,isolation_level=None)
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS revisions(
          lesson TEXT NOT NULL,scope TEXT NOT NULL,version INTEGER NOT NULL,
          body TEXT NOT NULL,checksum TEXT NOT NULL,
          PRIMARY KEY(lesson,scope,version));
        CREATE TRIGGER IF NOT EXISTS immutable_update BEFORE UPDATE ON revisions
          BEGIN SELECT RAISE(ABORT,'immutable'); END;
        CREATE TRIGGER IF NOT EXISTS immutable_delete BEFORE DELETE ON revisions
          BEGIN SELECT RAISE(ABORT,'immutable'); END;""")
    def close(self):self.db.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
    def history(self,lesson,scope):
        previous=''
        rec=[]
        for v,b,h in self.db.execute('SELECT version,body,checksum FROM revisions WHERE lesson=? AND scope=? ORDER BY version',(lesson,scope)):
            if v!=len(rec)+1 or h!=digest([lesson,scope,v,previous,b]):raise ValueError('damaged gap log')
            rec.append(json.loads(b));previous=h
        return rec,previous
    def record(self,lesson,scope,snapshot):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            history,prev=self.history(lesson,scope)
            b=wire(snapshot)
            if not history or wire(history[-1])!=b:
                v=len(history)+1
                h=digest([lesson,scope,v,prev,b])
                self.db.execute('INSERT INTO revisions VALUES(?,?,?,?,?)',(lesson,scope,v,b,h))
                history.append(json.loads(b))
            self.db.commit()
            return len(history),history[-1]
        except BaseException:
            self.db.rollback()
            raise
    def scan(self,lesson,scope,raw,numbers,other=None,reports=None):
        rows=parse(raw)
        numbers=sorted(set(numbers))
        found=observe(rows,numbers,other=parse(other) if other is not None else None,reports=reports)
        snap=dict(policy=sha(Path(__file__).read_bytes()),source=sha(raw),second=sha(other) if other else None,coverage=numbers,
                  observations=found,training_permission=False)
        # Even a vanished flag does not prove that the old ambiguity was resolved.
        return self.record(lesson,scope,snap)

    def pending(self,lesson,scope):
        history,_=self.history(lesson,scope)
        if not history:raise LookupError('no observation')
        current=history[-1]['observations']
        seen={k for rev in history for k in rev['observations']}
        result={}
        for k in sorted(seen,key=int):
            item=current.get(k,dict(cue=int(k),state='recheck',guesses=[]))
            past={s['kind'] for rev in history for s in rev['observations'].get(k,{}).get('signals',[])}
            removed=past-{s['kind'] for s in item.get('signals',[])}
            if removed:
                item=dict(item,state='recheck',removed_signals=sorted(removed))
            result[k]=item
        return result
