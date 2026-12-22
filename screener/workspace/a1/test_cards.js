'use strict';
const assert=require('node:assert/strict'),C=require('./cards');
(async()=>{
  const context={schema:'hq.context.v1',mode:'archive',symbol:'ETHUSDT',side:1,caseId:'eth',rules:'test',stageIndex:3,asOf:900000,chartMinutes:15};
  const signal={kind:'reaction'},card=await C.archive(context,signal);
  const resolve=()=>({context,signal});
  const empty={mode:'practice',outcomeVisible:true,card,context,events:[]};
  const decide=(row,choice,reason='тест')=>C.append(row,'decision',{choice,reason});
  const plan={entry:'12',stop:'10.01',target:'14',target2:'18',share:50,risk:'1',minutes:30,reason:'идея',invalidation:'под уровнем'};
  const waiting=decide(empty,'wait'),skipped=decide(waiting,'skip');
  assert.throws(()=>decide(empty,'cancel'));assert.throws(()=>decide(empty,'skip','  '));
  assert.throws(()=>decide(skipped,'wait'));assert.throws(()=>C.append(skipped,'plan',plan));
  const planned=C.append(waiting,'plan',plan),original=JSON.stringify(planned);
  const note='🐾 "рано"\nвторая строка <img onerror=x>';
  const annotated=C.append(planned,'note',{text:note});
  const fixed=C.append(annotated,'correction',{ref:2,text:'Изменить цель для проверки'});
  const final=decide(fixed,'cancel');
  assert.equal(C.replay(final).state,'cancel');
  assert.deepEqual(C.replay(final).plan,plan);assert.equal(original,JSON.stringify(planned));
  assert.throws(()=>C.append(planned,'plan',plan));assert.throws(()=>C.append(planned,'correction',{ref:3,text:'x'}));
  for(const v of [{stop:null},{stop:'0'},{stop:'13'},{target2:'13'},{share:100},{risk:'-1'},{entry:'Infinity'},{minutes:0}])
    assert.throws(()=>C.append(waiting,'plan',{...plan,...v}));
  assert.throws(()=>C.append({...empty,card:{...card,signal:{kind:'cancel'}}},'plan',plan));
  assert.equal(card.plan,null);assert.deepEqual(card.events,[]);
  const book={format:C.format,rows:[final]},raw=JSON.stringify(book),restored=await C.validate(JSON.parse(raw),resolve);
  assert.equal(restored.rows[0].events[2].data.text,note);assert.equal(restored.rows[0].mode,'practice');
  assert.deepEqual(C.merge(book,restored),book);
  assert.throws(()=>C.merge(book,{rows:[waiting]}));
  for(const mutate of [r=>r.card.events.push({}),r=>r.card.contextSha256='0',r=>r.context.asOf++,r=>r.mode='market',r=>r.events[1].seq=4,r=>r.events[0].type='fill',r=>r.card.plan=plan]){
    const copy=JSON.parse(raw);mutate(copy.rows[0]);await assert.rejects(C.validate(copy,resolve));
  }
  const store=new Map(),storage={getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v)};
  store.set('market','untouched');
  C.save(storage,'training',null,book);
  assert.throws(()=>C.save(storage,'training',null,{format:C.format,rows:[]}));
  assert.throws(()=>JSON.parse(raw.slice(0,-4)));
  assert.equal(store.get('training'),raw);assert.equal(store.get('market'),'untouched');
  console.log('OK · archive isolation, plan, transitions, notes, conflicts, restore, integrity');
})().catch(e=>{console.error(e);process.exitCode=1});
