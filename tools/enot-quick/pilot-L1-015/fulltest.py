from check import *
root=Path('sim').resolve()
meta=json.loads(max(root.rglob('lesson.json'),key=lambda p:p.stat().st_mtime_ns).read_bytes())
assert meta['count']==411614 and len(meta['cues'])==2324
s=sequence.plan(None,meta)
for b in s:
 ctx={x[0] for x in b['context']}
 observed=ctx|{x['number'] for x in b['lines']}
 for x in c:
    if x['end_ms']>=round(b['shots'][0]['t']*1000)-30000 and x['start_ms']<=round(b['shots'][-1]['t']*1000)+30000:
        assert x['number'] in observed
print('OK',len(s),'blocks, 2324 real subtitles + simulated timeline')
shots=[x for x in meta["picks"] if 4005.8<=x['t']<4006.4]
print(shots)
assert len(shots)>=2
with tempfile.TemporaryDirectory() as tmp, ExitStack() as st:
    import shutil
    folder=Path(tmp)/'lesson'
    shutil.copytree(max(root.rglob('lesson.json'),key=lambda p:p.stat().st_mtime_ns).parent,folder)
    st.enter_context(patch.object(readers,'check',lambda s:'stub'))
    st.enter_context(patch.object(readers,'probe',lambda s,e:None))
    st.enter_context(patch.object(readers,'request',reply))
    limit=readers.Limit()
    results=readers.review(folder,meta,limit)
    for k,v in results.items():print(k, v['ok'],v['text'][:180])
    assert all(v['ok'] for v in results.values())
    obj=delivery.compose(meta,delivery.source_id(folder,meta)[1],results)
    import video_memory_v2 as vm
    assert vm.read_lesson(vm.validate(obj),vm.pack(obj).get)==obj
    print('OK full mock',len(s),limit.used)
