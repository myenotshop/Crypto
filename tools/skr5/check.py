"""Local checks for DATA01. Uses only the registered offline test engine."""
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from audit import cut, inspect, lr, require
import test_listing_radar as fixtures
from test_listing_radar import FIRST, LAST, MID, D, NEW, PLAN, mark, change

TWO=replace(PLAN,initial=(D,),moments=(FIRST,LAST))

def fixture(plan,key,records,root):
    ordered=sorted(records,key=lambda r:r['got_ms'])
    return fixtures.capture(root,plan,key,ordered)

def times():
    key=lr.pin(TWO)
    at=LAST.at_ms
    offsets=(-1,0,1,399,400,401)
    checked={}
    for old_delay,new_delay,mark_delay in product(offsets,repeat=3):
        # Effective at the beginning of the prior minute in strict sequence.
        effective=LAST.rule.end_ms-60000
        records=[mark(FIRST,0),
                 change(1,'delist',D,effective-1,at+old_delay),
                 change(2,'list',NEW,effective,at+new_delay),
                 dict(mark(LAST,2),got_ms=at+mark_delay,through_ms=min(at+mark_delay,at))]
        records.sort(key=lambda r:r['got_ms'])
        with TemporaryDirectory() as tmp:
            src=fixture(TWO,key,records,Path(tmp))
            r=cut(TWO,key,LAST,records,src.prefixes[LAST.snapshot])
            # Independent expectation: after a relist the captured code favours #2
            # even if its matching delist has not yet arrived. Completeness is separate.
            seen=[NEW] if new_delay<=0 else ([] if old_delay<=0 else [D])
            status=('no_mark' if not 0<=mark_delay<=400 else
                    'gap' if max(old_delay,new_delay)>400 else
                    'verified' if seen==[NEW] else 'different')
            actual=[NEW] if status in ('verified','different') else None
            require((r['status'],r['seen'],r['checked'])==(status,seen,actual),'deadline semantics')
            checked[status]=checked.get(status,0)+1
            # The reference rejects a message after its final registered deadline.
            # Project the capture onto the identical registered time window.
            allowed=[x for x in records if x['got_ms']<=LAST.deadline_ms]
            with TemporaryDirectory() as other:
                ref=lr.resolve(TWO,key,fixture(TWO,key,allowed,Path(other)))
                require((ref[1]['status'],ref[1]['known'],ref[1]['actual'])==
                        (status,seen,actual),'reference')
    require(sum(checked.values())==216,'coverage')
    return checked

def scenarios():
    key=lr.pin(TWO)
    at=LAST.at_ms
    effective=LAST.rule.end_ms-60000
    removal=change(1,'delist',D,effective-1,at-1)
    added=change(2,'list',NEW,effective,at)
    records=[mark(FIRST,0),removal,added,mark(LAST,2)]
    def replay(recs):
        with TemporaryDirectory() as tmp:
            evidence=fixture(TWO,key,recs,Path(tmp))
            return inspect(TWO,key,evidence,{})
    # Prefix-only test data intentionally have no scan seals. Global coverage stays closed.
    first=replay(records)
    require(first['global_status']=='invalid' and first['checks'] is None,'no source scan')
    require(first['views'][0]['checked']==[D] and first['views'][1]['checked']==[NEW],'uid changed')
    second=replay(records+[added,mark(LAST,2)])
    require(second['views'][1]['checked']==[NEW] and
            second['views'][1]['prefix']!=first['views'][1]['prefix'],'duplicate material')
    later=replay(records+[dict(added,got_ms=at+1)])
    require(later['views']==first['views'],'late duplicate')
    conflict=replay(records+[dict(added,uid='TEST-E#1',got_ms=at+1)])
    require(conflict['views'][0]==first['views'][0] and conflict['views'][1]['status']=='conflict'
            and conflict['checks'] is None,'late contradiction')
    counter=replay(records+[dict(mark(LAST,1),got_ms=at+40)])
    require(counter['views'][1]['status']=='conflict' and counter['global_status']=='invalid',
            'broken coverage')
    missing=replay(records[:-1])
    require(missing['views'][1]['checked'] is None and missing['views'][1]['status']=='no_mark',
            'unknown, not empty')
    empty=replay([records[0],removal,mark(LAST,1)])
    require(empty['views'][1]['status']=='empty_universe' and empty['views'][1]['checked']==[],
            'proved empty')
    shortened=replay([records[0],removal,dict(added,effective_ms=effective+1),records[-1]])
    require(shortened['views'][1]['status']=='partial_listing_minute','partial')
    # Both members of the ticker transition remain visible on late delivery.
    missed=replay([records[0],dict(removal,got_ms=at+1),dict(added,got_ms=at+2),records[3]])
    require(missed['views'][1]['membership']=={D:'absent_at_check',NEW:'missed_at_capture'},
            'ticker collapsed')
    require(missing['views'][1]['membership']=={NEW:'not_established'},'unknown shown as rejected')
    require(empty['views'][1]['membership']=={},'known empty')
    return {name:[x['status'] for x in r['views']] for name,r in [
        ('late_relist',missed),
        ('relist',first),('repeated',second),('later_repeat',later),('conflicting_seq',conflict),
        ('broken_mark',counter),('missing_mark',missing),('empty',empty),('partial',shortened)]}

def sealed():
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        key,src,scans,_=fixtures.prepare(root)
        good=inspect(PLAN,key,src,scans)
        require(good['global_status']=='covered' and good['roster_size']==11,'source')
        without={k:v for k,v in scans.items() if k!=MID.snapshot}
        partial=inspect(PLAN,key,src,without)
        missing=[x for x in partial['checks'] if x['status']=='missing']
        require(partial['global_status']=='partial' and len(missing)==3 and
                all(x['recorded'] is None and x['confirmed'] is None for x in missing),
                'lost scan treated as rejection')
        def feed(messages,name):
            raw=lr.as_bytes(messages)
            path=root/name
            path.write_bytes(raw)
            return replace(src,path=path,head=lr.trial.digest(raw))
        records=fixtures.stream()
        # Drop last mark, after all captures. No earlier prefix changes.
        no_mark=feed(records[:-1],'gap')
        incomplete=inspect(PLAN,key,no_mark,scans)
        require(incomplete['global_status']=='unverified_listing' and incomplete['checks'] is None
                and incomplete['views'][:2]==good['views'][:2],'lost proof')
        # A late correction to an earlier event invalidates the complete journal.
        late=dict(records[1],uid='TEST-C#1',got_ms=LAST.deadline_ms)
        conflict=feed(records+[late],'conflict')
        result=inspect(PLAN,key,conflict,scans)
        require(result['global_status']=='invalid' and result['checks'] is None
                and result['views'][:2]==good['views'][:2]
                and result['views'][2]['status']=='conflict','future conflict')
        # Earlier promise explicitly contradicted by an event known only later.
        broken=feed(records+[change(3,'list','TEST-Z#1',FIRST.at_ms,LAST.deadline_ms)],'broken')
        invalid=inspect(PLAN,key,broken,scans)
        require(invalid['checks'] is None and invalid['views'][:2]==good['views'][:2]
                and invalid['global_status']=='invalid','retroactive contradiction')
        reversed_msgs=records[:2]+[records[3],records[2],records[4]]
        wrong_time=inspect(PLAN,key,feed(reversed_msgs,'out_of_order'),scans)
        require(wrong_time['global_status']=='invalid' and not wrong_time['views'],'clock inversion')
        prefixes=dict(src.prefixes)
        prefixes[MID.snapshot] = dict(prefixes[MID.snapshot],prefix='bad')
        bad_prefix=inspect(PLAN,key,replace(src,prefixes=prefixes),scans)
        require(bad_prefix['global_status']=='invalid' and bad_prefix['checks'] is None
                and bad_prefix['views'][1]['status']=='invalid_prefix','wrong receipt')
        require(bad_prefix['views'][0]==good['views'][0] and
                bad_prefix['views'][2]==good['views'][2],'lost neighbouring evidence')
        # Replace one sealed snapshot. The journal remains usable, the scan does not.
        with scans[MID.snapshot].path.open('ab') as f:
            f.write(b' ')
        changed=inspect(PLAN,key,src,scans)
        require(changed['global_status']=='invalid' and changed['checks'] is None,'resealed scan')
        src.path.write_bytes(b'[]')
        bad=inspect(PLAN,key,src,scans)
        require(not bad['views'] and bad['global_status']=='invalid','changed journal')
        cases=dict(complete=good,lost_scan=partial,lost_mark=incomplete,late_conflict=result,
                   broken_prior_mark=invalid,changed_scan=changed,changed_journal=bad,
                   wrong_time=wrong_time,wrong_prefix=bad_prefix)
        require(all(r['entry_allowed'] is False for r in cases.values()),'forbidden admission')
        return {name:dict(status=r['global_status'],roster_size=r['roster_size'],
                          views=[x['status'] for x in r['views']],
                          missing_pairs=sum(x['status']=='missing' for x in r['checks'])
                                        if r['checks'] is not None else None,
                          cause=r.get('cause')) for name,r in cases.items()}

if __name__=='__main__':
    from test_marks import probe
    print(json.dumps(dict(boundaries=times(),relist=scenarios(),sealed=sealed(),marks=probe(),
                          entry_allowed=False),indent=2,sort_keys=True,ensure_ascii=False))
