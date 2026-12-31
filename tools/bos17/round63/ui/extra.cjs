
one('Обратная опора · при перемотке нет будущих меток, старый пройденный HH не используется',async()=>{
 const m=exchange(),q=900000;
 m.now=floor(Date.now(),q)+20000;
 const series=[...Array.from({length:25},(_,i)=>100+i),121,117,111,118,122,126,128,130,120,109,111,106,102];
 m.shape=t=>{
   const i=series.length+(t-floor(m.now,q))/q;
   const c=series[i]??100,o=series[i-1]??100;
   return [o,Math.max(o,c)+(o>c?.1:.2),Math.min(o,c)-(o<c?.1:.2),c];
 };
 const s=await start(m);
 try{
  await s.until('source','live');await s.page.click('#chLayer');
  A.match(await s.page.innerText('#chWait'),/Нет действующей точки HH.*крайняя тень/);
  await s.page.click('#chPrev');A.match(await s.page.innerText('#chWait'),/Обратный BOS/);await s.page.click('#chPrev');A.doesNotMatch(await s.page.innerText('#chWait'),/Обратный BOS/);
  await s.page.selectOption('#chStudy','swing');A.doesNotMatch(await s.page.innerText('#chWait'),/крайняя тень/);
 }finally{await s.done()}
});

one('Д61 · крайняя тень 135 и действующий HH не смешиваются, спор не исчезает при CONF по тени',async()=>{
 const m=exchange(),q=900000;
 m.now=floor(Date.now(),q)+20000;
 const series=[...Array.from({length:25},(_,i)=>100+i),121,117,111,118,122,126,128,130,125,121,117,109,106,102,131,132,133,100,99,98];
 m.shape=t=>{
   const i=series.length+(t-floor(m.now,q))/q;
   const c=series[i]??100,o=series[i-1]??100;
   return [o,i===36?135:Math.max(o,c)+(o>c?.1:.2),Math.min(o,c)-(o<c?.1:.2),c];
 };
 const s=await start(m);
 try{
  await s.until('source','live');await s.page.click('#chLayer');
  A.match(await s.page.innerText('#chContext'),/CONF\?.*без оценки/);
  A.match(await s.page.innerText('#chWait'),/Спорный BOS по HH.*CONF только по расчёту от тени/);
  for(let i=0;i<3;i++)await s.page.click('#chPrev');
  A.match(await s.page.innerText('#chWait'),/HH 130.*крайняя тень 135.*три тела/);
  await s.page.click('#chPrev');
  A.doesNotMatch(await s.page.innerText('#chWait'),/три тела/);
  A.match(await s.page.innerText('#chWait'),/Обратный BOS/);
  await s.page.selectOption('#chMode','high');
  await s.page.click('#chBack');
  const note=await s.page.innerText('#chNote');
  A.match(note,/HH.*Обратная точка/);
  await s.page.selectOption('#chMode','low');
  A.doesNotMatch(await s.page.innerText('#chNote'),/Обратная точка/);
  await s.page.selectOption('#chMode','all');
  A.equal(await s.page.innerText('#chNote'),note);
 }finally{await s.done()}
});
