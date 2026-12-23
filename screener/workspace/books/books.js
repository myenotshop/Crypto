function mountBooks(series) {
  const el = id => document.getElementById('ob'+id);
  const dialog=el(''), at=el('At'), scenario=el('Case');
  const clock=ms=>new Date(ms).toISOString().slice(11,23);
  const fixed=(x,n=2)=>x.toFixed(n);
  const mid=f=>(f.bid+f.ask)/2;
  let timer=null;
  function draw() {
    const i=+at.value, time=(i+5)*1000;
    const test=scenario.value==='gap', absent=scenario.value==='none';
    const gap=test && series[0][i]?.gap;
    const spot=gap || absent ? null : series[0][i], perp=series[1][i];
    const max=Math.max(.0001,...[spot,perp].flatMap(f=>f?[...f.bids,...f.asks]:[]));
    function render(name, f, message) {
      const head='<div class="obTitle">'+name+'</div>';
      if(!f) return head+'<div class="obMissing">'+message+'</div>';
      const row=(cls,l,r)=>'<div class="obLine '+cls+'"><span>'+l+'</span><span>'+r+'</span></div>';
      function band(j,sell) {
        const price=sell ? f.ask+j/10 : f.bid-j/10, qty=(sell?f.asks:f.bids)[j];
        return '<div class="obLine '+(sell?'obSell':'obBuy')+'"><i style="width:'+qty*100/max+'%"></i><span>'+
          fixed(price)+'</span><span class="obQty">'+fixed(qty,4)+'</span></div>';
      }
      return head+'<div class="obSub">'+clock(time-Math.ceil(f.age/1000))+' UTC · '+Math.ceil(f.age/1000)+' мс</div>'+
        row('obSmall','Цена, USDT','Объём, ETH')+
        [4,3,2,1,0].map(j=>band(j,true)).join('')+
        row('obSpread','Спред',fixed(f.ask-f.bid))+
        [0,1,2,3,4].map(j=>band(j,false)).join('')+
        '<div class="obFoot obSmall">До 100-го уровня<br>↓ '+fixed(f.down,4)+'% &nbsp; ↑ '+fixed(f.up,4)+'%</div>';
    }
    el('Time').textContent=clock(time).slice(0,8)+' UTC';
    el('Basis').textContent=spot && perp ? 'Фьючерс − спот   '+fixed(mid(perp)-mid(spot),3)+' USDT' : 'Сравнение недоступно';
    el('Spot').innerHTML=render('Спот',spot,absent?'Нет спота':gap?'Разрыв · ждём снимок':'Данные устарели');
    el('Perp').innerHTML=render('Фьючерс USD-M',perp,'Данные устарели');
    el('Info').textContent=absent?'Только фьючерс':test?
      (gap?'Потеря обновления · '+(310-i)+' с до снимка':i>=310?'Синхронизация восстановлена':'Тестовый разрыв в 00:05:05'):
      'Группа 0,10 USDT · '+i+' / 600 с';
    el('Back').disabled=i===0;
    el('Forward').disabled=i===600;
    if(i===600) pause();
  }
  function pause() {
    clearInterval(timer);
    timer=null;
    el('Play').textContent=+at.value===600?'Сначала':'Пуск';
  }
  function play() {
    if(+at.value===600){at.value=0;draw()}
    el('Play').textContent='Пауза';
    timer=setInterval(()=>{at.value=+at.value+1;draw()},1000/+el('Speed').value);
  }
  el('Open').onclick=()=>{dialog.showModal();draw()};
  el('Close').onclick=()=>dialog.close();
  dialog.addEventListener('close',pause);
  document.addEventListener('visibilitychange',()=>{if(document.hidden) pause()});
  at.oninput=()=>{pause();draw()};
  el('Play').onclick=()=>timer===null?play():pause();
  el('Speed').onchange=()=>{if(timer!==null){pause();play()}};
  for(const [button,delta] of [['Back',-1],['Forward',1]]) {
    el(button).onclick=()=>{at.value=+at.value+delta;pause();draw()};
  }
  scenario.onchange=()=>{if(scenario.value==='gap')at.value=300;pause();draw()};
}
