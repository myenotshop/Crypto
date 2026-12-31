;(()=>{
 const el=id=>document.getElementById(id);
 let files=[],blocked=false,initialTab=true;
 function tab(idea,video=false){
  el('videoPane').hidden=!video;
  el('videoTab').classList.toggle('main',video);
  el('ideaPane').hidden=!idea;el('studyPane').hidden=idea||video;
  el('ideaTab').classList.toggle('main',idea);el('studyTab').classList.toggle('main',!idea&&!video);
  if(idea)el('ideaBody').focus();
 }
 for(const id of ['ideaTab','ideaJump','studyTab','studyJump'])el(id).onclick=()=>tab(id.startsWith('idea'));
 let revision='',recentRows=[],tickNum=0,videoSerial='',videoToken='',auditToken='';
 el('videoTab').onclick=()=>tab(false,true);
 for(const k of ['folder','files','resume','pause','stop'])el('v'+k).onclick=()=>act('video-'+k,{token:videoToken,voice:el('voiceCheck').checked===true});
 function drawVideo(v){
  videoToken=v.token;const total=v.rows.length,ok=v.rows.filter(x=>x.state==='ok').length;
  el('videoBar').max=total||1;el('videoBar').value=ok;
  el('videoNote').textContent=(v.note||'Можно добавить несколько видео')+(v.busy?' · '+v.elapsed+' с':'')+(total?' · готовы '+ok+' / '+total:'');
  el('voiceCheck').disabled=el('vfolder').disabled=el('vfiles').disabled=v.busy;
  el('vresume').hidden=v.busy||!v.rows.some(x=>['error','wait'].includes(x.state));
  el('vpause').hidden=!v.busy;el('vstop').disabled=!v.busy&&!v.rows.some(x=>x.state==='wait');
  const serial=JSON.stringify(v.rows);if(serial===videoSerial)return;videoSerial=serial;
  el('videoRows').replaceChildren(...v.rows.map((x,id)=>{
   const row=node('div',undefined,'videoRow');
   row.append(node('strong',(id+1)+' · '+x.name),node('span',x.note));
   if(x.state==='ok')row.append(btn('Кадры и субтитры ↗',()=>act('video-open',{id})));
   if(x.state==='error')row.classList.add('bad');
   return row;
  }));
 }
 async function rpc(cmd,extra={}){
  const r=await fetch('desk',{method:'POST',headers:{'Content-Type':'application/json','X-Enot-View':'1'},body:JSON.stringify({cmd,...extra})});
  if(!r.ok)throw Error('Открой Координатор заново.');
  const x=await r.json();if(x.error)throw Error(x.error);return x
 }
 function showFiles(){
  const target=el('pendingFiles');target.replaceChildren();
  files.forEach((f,i)=>target.append(btn(f.name+'  ×',()=>{files.splice(i,1);showFiles()})))
 }
 const names={wait:'В очереди',prepare:'Подготовка',running:'Изучаю',done:'Ответ готов',error:'Нужна проверка',uncertain:'Исход неясен',skip:'Отложено'};
 function draw(x){
  const s=x.lesson,rows=x.rows||recentRows;drawVideo(x.video);auditToken=s.token;
  if(initialTab){initialTab=false;if(x.video.busy)tab(false,true);else if(s.saved)tab(false)}
  el('amount').textContent=rows.length;
  el('queueNote').textContent='Идеи в очереди · '+rows.filter(r=>r.status==='wait').length+'   ·   Готово · '+rows.filter(r=>r.status==='done').length+'   ·   Л1 · '+(s.busy?'локальная проверка':'полный разбор отключён');
  el('reviewList').textContent=s.issues.join('\n');
  el('studyBar').value=s.done;el('studyInfo').textContent=s.info+' · '+s.done+' / '+s.total;
  el('audit').disabled=s.busy;el('auditStop').disabled=!s.busy;el('auditOpen').hidden=!s.report;
  if(x.rows===null)return;
  recentRows=x.rows;revision=x.revision;
  const list=el('ideaRows'),open=new Set([...list.querySelectorAll('details[open]')].map(e=>e.id));list.replaceChildren();
  for(const r of rows){
   const d=node('details');d.id='idea-'+r.id;d.open=open.has(d.id);
   const summary=node('summary','№'+r.id+'  ·  '+names[r.status]+'  ·  '+(r.text||r.links[0]||r.files[0]).slice(0,95));
   d.append(summary,node('p',r.at+'   '+r.files.join('  ·  '),'note'),node('div',r.text,'answer'));
   for(const u of r.links){const a=node('a',u);a.href=u;a.rel='noopener noreferrer';a.target='_blank';d.append(a,node('br'))}
   if(r.result){
    const box=node('p',undefined,'answer');
    for(const piece of r.result.split(/(https?:\/\/[^\s<>\[\]()]+)/g)){
     if(/^https?:\/\//.test(piece)){const a=node('a',piece);a.href=piece;a.target='_blank';a.rel='noopener noreferrer';box.append(a)}
     else box.append(document.createTextNode(piece))
    }
    d.append(box)
   }
   if(['uncertain','error'].includes(r.status)){
    d.open=true;d.append(btn('Повторить',()=>{if(r.status==='error'||confirm('Результат запроса неизвестен. Повтор может потратить лимит. Продолжить?'))act('retry',{id:r.id})}),btn('Отложить и взять следующую',()=>act('skip',{id:r.id})))
   }
   list.append(d)
  }
 }
 async function tick(){try{const seq=++tickNum;const x=await rpc('state',{revision});if(seq===tickNum)draw(x)}catch(e){el('deskError').textContent='Нет связи с локальной программой. Открой Координатор 4.5.'}}
 async function act(cmd,extra={}){
  if(blocked&&!cmd.endsWith('-stop'))return;blocked=true;el('deskError').textContent='';
  try{
   const x=await rpc(cmd,extra);
   if(cmd==='pick'){files.push(...x.files);showFiles()}
   if(cmd==='add'){el('ideaBody').value='';el('ideaUrl').value='';files=[];showFiles();el('ideaHint').textContent=(x.duplicate?'Уже в списке · №':'Принято · №')+x.number}
   await tick()
  }catch(e){el('deskError').textContent=e.message}finally{blocked=false}
 }
 el('ideaPick').onclick=()=>act('pick');
 el('ideaPut').onclick=()=>act('add',{text:el('ideaBody').value,links:el('ideaUrl').value,tokens:files.map(f=>f.token)});
 el('audit').onclick=()=>act('audit');
 el('auditStop').onclick=()=>act('audit-stop',{token:auditToken});
 el('auditOpen').onclick=()=>act('audit-open');
 tick();setInterval(tick,1200)
})();
