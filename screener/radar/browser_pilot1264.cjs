'use strict';
// Y: strictly local synthetic browser pilot; no product launch, live source,
// automatic refresh, archive, radar, external bridge, or trading.
const fs=require('node:fs'),crypto=require('node:crypto');
const PIN='ca1cd119eaa4d6fc0e86e8afdf44c5f7d78907c09803297cfa3eb7348fe43bea';
// Default budget covers two bounded W requests (4.5 s each) plus UI margin.
// Shorter values are permitted only in this synthetic fixture builder.
function buildPilot(html,{replyDeadlineMs=10000}={}){
 if(!Number.isSafeInteger(replyDeadlineMs)||replyDeadlineMs<50||replyDeadlineMs>10000)throw Error('pilot-deadline');
 const raw=fs.readFileSync(html);
 if(crypto.createHash('sha256').update(raw).digest('hex')!==PIN)throw Error('graph-pin');
 const text=raw.toString('utf8'),start=text.indexOf("const frames={'1m':'1 м'");
 if(start<0)throw Error('graph-start');
 const graph=text.slice(start);
 function take(a,b){if(graph.split(a).length!==2||graph.split(b).length!==2)throw Error('graph-marker:'+a);const i=graph.indexOf(a),j=graph.indexOf(b,i+1);if(j<=i)throw Error('graph-order');return graph.slice(i,j)}
 // Reuse exact audited SVG rendering + structure calculation, not legacy
 // archive payload, market(), radar, scheduler, fetch, UI network handlers.
 let code=take("const frames={'1m':'1 м'","function tradeBars(")+take('const stamp=','if(typeof module')+take('function equalExtremes(','// Single logical intent');
 // Reuse the pinned graph renderer, adding only explicit selected semantics.
 // Fail closed if its exact template marker is missing or duplicated.
 const markAttr="role=\"button\" aria-label=\"'+m.tag";
 const selectedAttr="role=\"button\" aria-pressed=\"'+(k===selected?'true':'false')+'\" aria-label=\"'+m.tag";
 if(code.split(markAttr).length!==2)throw Error('pilot-mark-attribute-marker');
 code=code.replace(markAttr,selectedAttr);
 if(/<\/script/i.test(code))throw Error('unexpected-script-end');
 return `<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'; base-uri 'none'; form-action 'none'"><title>Енот · локальный стенд M1</title><style>
 :root{color-scheme:dark;font:16px system-ui;color:#eef3fb;background:#0b1018}body{margin:32px auto;padding:0 20px;max-width:1140px}h1{margin:12px 0}button,select{font:inherit;background:#172538;color:inherit;border:1px solid #35465c;border-radius:6px;padding:9px}button:disabled{opacity:.5}#swCanvas{overflow:auto;min-height:414px;background:#101b29;border:1px solid #293c53;border-radius:6px}#swCanvas g[data-mark]:focus rect{stroke:white;stroke-width:2.5}#swNote{white-space:pre-line;color:#b6c7db}#swStatus{min-height:28px;color:#f4c775}.controls{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.source{color:#62e1bc;font-weight:700}
 </style><main id="enotSwing"><div class="source">СИНТЕТИКА · НЕ РЫНОК · M1</div><h1 id="swHeading">Нет текущего снимка</h1><div class="controls"><label>Монета <select id="swSymbol"><option>SYNUSDT</option><option>ALTUSDT</option></select></label><button id="swRefresh" disabled>Обновить снимок</button><button id="swAck" disabled>Отметить все неизвестные исходы</button><label><input id="swLayer" type="checkbox" checked> Разметка</label><label>Ширина <select id="swWidth"><option>1</option><option>2</option><option>3</option></select></label><label>Точки <select id="swMode"><option value="all">Все</option><option value="low">Минимумы</option><option value="high">Максимумы</option></select></label></div><p id="swStatus" role="status">Подключение локального стенда</p><p id="swMeta"></p><div id="swCanvas"></div><p id="swCount"></p><p id="swWait"></p><p id="swNote" aria-live="polite"></p><input id="swRange" type="range" hidden><span id="swPeriods" hidden></span><span id="swTv" hidden></span></main><script>
 'use strict';(()=>{const root=document.getElementById('enotSwing'),el=id=>root.querySelector('#sw'+id);
 let f='1m',symbol='SYNUSDT',source='',rows=[],end=0,chosen=-1,current=[],active=false,draft=null;
 ${code}
 const doc=crypto.randomUUID();let rev=0,enabled=false,confirmedReceiptFault=null,confirmedClosed=false;
 const selected=()=>el('Symbol').value;
 const status={checking_context:'Проверяется состояние локальной сессии…',marking_history:'Проверяется запись отметки…',no_current_snapshot:'Нет текущего снимка. Нужен явный запрос.',loading:'Загрузка синтетики…',current_synthetic:'Синтетический снимок · закрытые свечи · кандидат подтверждён до передачи; журнал после передачи не проверен',historical_delivery_unresolved:'Историческая доставка неизвестна. Обновление закрыто до явной отметки; отметка не разрешает новый запрос.',failed_unknown_delivery:'Доставка неизвестна · снимка нет. Не подтверждена возможность нового запроса.',failed_not_dispatched:'Последний GET не отправлен · допуск закрыт · снимка нет. Новый запрос только явно; допуск проверяется отдельно.',failed_invalid_payload:'Ответ получен, JSON непригоден · снимка нет. Только явный новый запрос; допуск проверяется отдельно.',failed_no_candidate:'Нет допустимого снимка',receipt_fault:'Ошибка журнала · снимка нет. Повтор недоступен; необходим проверенный перезапуск сессии.',closed:'Локальная сессия закрыта · снимка нет. Для продолжения нужен новый явно открытый стенд с рабочей сессией.',busy_current:'Предыдущая попытка ещё завершается. Повтори явно после завершения.',bridge_timeout:'Ответ не получен в срок · доставка неизвестна · снимка нет. Повтор только явно.',bridge_fault:'Локальная связь не подтверждена · снимка нет. Повтор только явно.'};
 function clear(state){rows=[];end=0;chosen=-1;current=[];draft=null;el('Canvas').replaceChildren();el('Heading').textContent='Нет текущего снимка · '+selected()+' · M1';for(const id of ['Meta','Count','Wait','Note'])el(id).textContent='';el('Status').textContent=status[state]||status.bridge_fault;el('Status').dataset.state=state;delete el('Status').dataset.reason;el('Ack').disabled=state!=='historical_delivery_unresolved'}
 // A confirmed journal fault is sticky for this document, even if the next
 // select response is lost or stale. Only a fresh document can re-observe
 // an explicitly restarted session. The optional mark evidence is specific
 // to attempted historical writes, never inferred from a non-ACK failure.
 function showReceiptFault(){clear('receipt_fault');if(confirmedReceiptFault?.markMayBePartial)el('Status').textContent+=' Отметка могла сохраниться частично.'}
 // This document never implicitly reconnects an explicitly closed session.
 function showClosed(){clear('closed');el('Symbol').disabled=true;el('Refresh').disabled=true}
 // AD host already verified the packet bytes. At the renderer boundary
 // reject absent or malformed evidence, not claim re-verification of raw data.
 function evidenceShape(pair){
   return Array.isArray(pair)&&pair.length===2&&pair.every((e,i)=>e!==null&&typeof e==='object'&&!Array.isArray(e)&&
     Object.keys(e).sort().join('|')==='bytes|endpoint|routeMode|sha256|source'&&
     e.endpoint===(i===0?'time':'klines')&&typeof e.sha256==='string'&&/^[0-9a-f]{64}$/.test(e.sha256)&&
     Number.isSafeInteger(e.bytes)&&e.bytes>=1&&e.bytes<=262144&&e.source==='synthetic_loopback'&&
     ['bound_fixture','legacy_fixture'].includes(e.routeMode))&&pair[0].routeMode===pair[1].routeMode;
 }
 // A decoded current snapshot is not a capability to introduce an open M1
 // candle at the page. Mirror the pinned market window (5..150 closed rows,
 // latest close present), then reuse setView's price/alignment validation.
 // This is consistency, not proof that serverTime/rows are authentic.
 function closedSnapshot(s){
   if(!s||typeof s.attempt!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(s.attempt)||
      !Number.isSafeInteger(s.serverTime)||s.serverTime<0||s.serverTime>8640000000000000||
      !Array.isArray(s.rows)||s.rows.length<5||s.rows.length>150)return false;
   const period=ms['1m'],now=s.serverTime;
   if(!s.rows.every(r=>Array.isArray(r)&&r.length===5&&Number.isSafeInteger(r[0])&&r[0]>=0&&r[0]+period<=now))return false;
   return s.rows.at(-1)[0]+2*period>now;
 }
 // Historical symbol counts are a host projection at reply time, not
 // authority over transport. Treat an invalid projection as a bridge fault.
 function historyShape(view){
   const h=view.unknownHistory;
   return view.snapshot===null&&view.source==='synthetic_loopback'&&view.context?.symbol===selected()&&view.context.interval==='1m'&&
     Array.isArray(h)&&h.length>0&&h.every((v,i)=>v!==null&&typeof v==='object'&&!Array.isArray(v)&&
       Object.keys(v).sort().join('|')==='count|symbol'&&typeof v.symbol==='string'&&/^[A-Z0-9]{1,24}USDT$/.test(v.symbol)&&
       Number.isSafeInteger(v.count)&&v.count>0&&(i===0||h[i-1].symbol<v.symbol));
 }
 function apply(view){
  if(confirmedReceiptFault){showReceiptFault();return}
  if(view?.state==='receipt_fault'&&view.source==='synthetic_loopback'&&view.context===null&&view.snapshot===null){confirmedReceiptFault={markMayBePartial:view.markMayBePartial===true};showReceiptFault();return}
  if(confirmedClosed||view?.state==='closed'){confirmedClosed=true;showClosed();return}
  if(view?.state==='historical_delivery_unresolved'){
    if(!historyShape(view)){clear('bridge_fault');return}
    clear(view.state);
    el('Status').textContent+=' История (монета и число попыток): '+view.unknownHistory.map(v=>v.symbol+' ('+v.count+')').join(', ')+'. Отметка относится ко всем незавершённым попыткам, а не только к выбранной монете.';
    return;
  }
  // This is a historical readback in the same session, not a live T query.
  if(view?.state==='no_current_snapshot'&&Object.hasOwn(view,'lastDispatchDenial')){
   const e=view.lastDispatchDenial,c=view.context;
   if(view.source!=='synthetic_loopback'||view.snapshot!==null||c?.symbol!==selected()||c.interval!=='1m'||!Number.isSafeInteger(c.generation)||c.generation<0||
      !e||typeof e!=='object'||Array.isArray(e)||Object.keys(e).sort().join('|')!=='attempt|endpoint|generation|reason|routeMode|source|symbol'||
      typeof e.attempt!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(e.attempt)||
      !Number.isSafeInteger(e.generation)||e.generation<0||e.generation>=c.generation||!['SYNUSDT','ALTUSDT'].includes(e.symbol)||
      !['time','klines'].includes(e.endpoint)||!['authority-unknown','authority-hold'].includes(e.reason)||e.source!=='synthetic_loopback'||!['bound_fixture','legacy_fixture'].includes(e.routeMode)){
     clear('bridge_fault');return;
   }
   clear(view.state);el('Status').textContent+=' Последний проверенный отказ T в этой сессии: '+e.symbol+', '+(e.endpoint==='time'?'время':'свечи')+' — '+(e.reason==='authority-hold'?'ограничение T.':'предыдущая доставка T была неизвестна.')+' Текущий допуск не проверен. Новый явный запрос проверит его отдельно.';
   return;
  }
  if(view?.state==='failed_not_dispatched'){
   const e=view.dispatchDenial,c=view.context;
   if(view.source!=='synthetic_loopback'||view.snapshot!==null||c?.symbol!==selected()||c.interval!=='1m'||!Number.isSafeInteger(c.generation)||c.generation<0||
      !e||typeof e!=='object'||Array.isArray(e)||Object.keys(e).sort().join('|')!=='endpoint|reason|routeMode|source'||
      !['time','klines'].includes(e.endpoint)||!['authority-unknown','authority-hold'].includes(e.reason)||e.source!=='synthetic_loopback'||!['bound_fixture','legacy_fixture'].includes(e.routeMode)){
     clear('bridge_fault');return;
   }
   clear(view.state);el('Status').textContent+=' Отказ: '+(e.endpoint==='time'?'время':'свечи')+'; '+(e.reason==='authority-hold'?'действует ограничение T.':'предыдущая доставка T неизвестна.');
   return;
  }
  if(view?.state==='current_synthetic'&&view.source==='synthetic_loopback'&&view.snapshot?.source==='synthetic_loopback'&&view.context?.symbol===selected()&&view.context.interval==='1m'&&evidenceShape(view.snapshot.readEvidence)&&closedSnapshot(view.snapshot)){
    setView(selected(),'1m',view.snapshot.rows,'СИНТЕТИКА · НЕ РЫНОК');el('Status').textContent=status.current_synthetic;el('Status').dataset.state='current_synthetic';el('Ack').disabled=true;
  }else clear(view?.snapshot===null&&Object.hasOwn(status,view.state)&&view.state!=='current_synthetic'?view.state:'bridge_fault')}
 // Verify exact serialized candidate against the digest written by R before
 // publication. This is corruption detection, NOT authentication of the
 // host/market or a new journal read. A coordinated substitute can still
 // replace both values plus context/request. Unchanged prior candidate pairs
 // cannot be relabeled as a new explicit command. Use a detached copy, so no object can change while
 // WebCrypto is awaiting. The accepted schema has only ASCII JSON values.
 // Only locally created tag identities may specialize the generic bridge
 // refusal. Exception messages from a transport (or host) do not establish
 // candidate evidence. These are page observations, never R/T outcomes.
 const candidateText=Object.freeze({
  candidate_context:'Ответ со снимком не соответствует текущему запросу. График не показан. Обновление только явно.',
  candidate_shape:'Полученный снимок или его контрольная сумма непригодны для проверки. График не показан. Обновление только явно.',
  candidate_digest:'Контрольная сумма полученного снимка не совпала с переданной. График не показан. Обновление только явно.',
  candidate_check_unavailable:'Локальная сверка контрольной суммы недоступна. График не показан. Обновление только явно.'
 });
 const candidateTags=Object.freeze(Object.fromEntries(Object.keys(candidateText).map(key=>[key,Object.freeze({})])));
 function showBridgeFailure(error){
   clear(error===timeoutTag?'bridge_timeout':'bridge_fault');
   const reason=Object.keys(candidateTags).find(key=>error===candidateTags[key]);
   if(reason){el('Status').dataset.reason=reason;el('Status').textContent=candidateText[reason]}
 }
 // Reject contradictory empty host projections before applying their status.
 // Does not authenticate a coherently forged same-context result, or infer any
 // additional transport outcome. UI-only states are never accepted from host.
 function emptyProjectionShape(request,reply){
   const v=reply.view;
   if(!v||typeof v!=='object'||Array.isArray(v)||v.source!=='synthetic_loopback'||v.snapshot!==null)return false;
   const op=request.op, state=v.state, keys=Object.keys(v).sort().join('|'), base='context|snapshot|source|state';
   if(state==='receipt_fault')return v.context===null&&
     (keys===base||keys==='context|markMayBePartial|snapshot|source|state'&&v.markMayBePartial===true);
   if(state==='closed')return v.context===null&&keys===base;
   if(state==='busy_current')return ['refresh','ack'].includes(op)&&v.context===null&&keys===base;
   const c=v.context,choice=op==='open'&&Object.hasOwn(reply,'retainedSymbol')?reply.retainedSymbol:request.sym;
   if(!c||typeof c!=='object'||Array.isArray(c)||Object.keys(c).sort().join('|')!=='generation|interval|symbol'||
      !['SYNUSDT','ALTUSDT'].includes(choice)||c.symbol!==choice||c.interval!=='1m'||!Number.isSafeInteger(c.generation)||c.generation<0)return false;
   if(state==='no_current_snapshot')return ['open','select','ack'].includes(op)&&
      (keys===base||['open','select'].includes(op)&&keys==='context|lastDispatchDenial|snapshot|source|state');
   if(state==='historical_delivery_unresolved')return ['open','select','refresh'].includes(op)&&keys==='context|snapshot|source|state|unknownHistory';
   if(state==='failed_not_dispatched')return op==='refresh'&&keys==='context|dispatchDenial|snapshot|source|state';
   return op==='refresh'&&['failed_invalid_payload','failed_unknown_delivery','failed_no_candidate'].includes(state)&&keys===base;
 }
 async function checkedReply(request,reply){
   if(reply?.doc!==request.doc||reply.rev!==request.rev)throw Error('bridge-context');
   const v=reply.view;if(v?.state!=='current_synthetic'){if(!emptyProjectionShape(request,reply))throw Error('bridge-projection');return reply}
   const s=v.snapshot,c=v.context,h=v.candidateSha256;
   if(v.source!=='synthetic_loopback'||!c||!Number.isSafeInteger(c.generation)||c.generation<0||
      !s||Object.keys(s).sort().join('|')!=='attempt|context|readEvidence|request|rows|serverTime|source'||
      s.source!=='synthetic_loopback'||!s.context||Object.keys(s.context).sort().join('|')!=='generation|interval|symbol'||
      !s.request||Object.keys(s.request).sort().join('|')!=='doc|rev'||
      !evidenceShape(s.readEvidence)||!closedSnapshot(s)||!s.rows.every(r=>r.slice(1).every(Number.isFinite))||
      typeof h!=='string'||!/^[0-9a-f]{64}$/.test(h))throw candidateTags.candidate_shape;
   if(request.op!=='refresh'||c.symbol!==request.sym||c.interval!=='1m'||
      s.context.symbol!==request.sym||s.context.interval!=='1m'||s.context.generation!==c.generation||
      s.request.doc!==request.doc||s.request.rev!==request.rev)throw candidateTags.candidate_context;
   // Pinned renderer's own price, alignment and gap checks before WebCrypto.
   try{validate(s.rows,'1m')}catch(_){throw candidateTags.candidate_shape}
   const encoded=JSON.stringify(s);
   if(/[^\\x00-\\x7f]/.test(encoded))throw candidateTags.candidate_shape;
   const copy={doc:reply.doc,rev:reply.rev,view:{state:v.state,source:v.source,context:{generation:c.generation,symbol:c.symbol,interval:c.interval},snapshot:JSON.parse(encoded),candidateSha256:h},
    ...(Object.hasOwn(reply,'retainedSymbol')?{retainedSymbol:reply.retainedSymbol}:{})};
   let digest;
   try{digest=await crypto.subtle.digest('SHA-256',Uint8Array.from(encoded,ch=>ch.charCodeAt(0)));
    if(Object.prototype.toString.call(digest)!=='[object ArrayBuffer]'||digest.byteLength!==32)throw Error('digest-result');
   }catch(_){throw candidateTags.candidate_check_unavailable}
   const hex=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('');
   if(hex!==h)throw candidateTags.candidate_digest;
   return copy;
 }
 // UI deadline is a consumption boundary, not cancellation or no-GET proof.
 // A rejected/late bridge promise is never used again, and no new command
 // is scheduled by the timer. The host may still be settling the attempt.
 const replyBudget=${replyDeadlineMs};
 const timeoutTag=Object.freeze({});
 async function bounded(request){
   const end=performance.now()+replyBudget;let timer;
   try{
     const deadline=new Promise((_,reject)=>{timer=setTimeout(()=>reject(timeoutTag),replyBudget)});
     const result=await Promise.race([Promise.resolve().then(()=>{if(performance.now()>=end)throw timeoutTag;return window.enotPilot(request)}).then(reply=>checkedReply(request,reply)),deadline]);
     // Timer callbacks can be delayed by event-loop stalls; enforce at consume.
     if(performance.now()>=end)throw timeoutTag;
     return {result,end};
   }catch(error){if(performance.now()>=end)throw timeoutTag;throw error}
   finally{clearTimeout(timer)}
 }
 async function send(op){if(confirmedClosed){showClosed();return}const n=++rev,sym=selected();if(confirmedReceiptFault)showReceiptFault();else clear(op==='refresh'?'loading':op==='ack'?'marking_history':'checking_context');el('Refresh').disabled=true;
   try{const {result:reply,end}=await bounded({doc,rev:n,op,sym});if(n!==rev||sym!==selected())return;if(performance.now()>=end)throw timeoutTag;if(reply?.doc!==doc||reply.rev!==n)throw Error('bridge-context');
    // Only the matching open reply may reproject a previous bound symbol.
    // Verify the entire context before changing selection; never accept a
    // snapshot on open. A racing explicit select wins by revision above.
    if(op==='open'){
     const has=Object.hasOwn(reply,'retainedSymbol'),choice=has?reply.retainedSymbol:sym,v=reply.view,c=v?.context;
     if(!['SYNUSDT','ALTUSDT'].includes(choice)||(has&&choice===sym)||!v||v.source!=='synthetic_loopback'||v.snapshot!==null||
        !['no_current_snapshot','historical_delivery_unresolved','receipt_fault','closed'].includes(v.state)||
        (['receipt_fault','closed'].includes(v.state)?c!==null:(!c||c.symbol!==choice||c.interval!=='1m'||!Number.isSafeInteger(c.generation)||c.generation<0)))throw Error('open-context');
     el('Symbol').value=choice;
    }else if(Object.hasOwn(reply,'retainedSymbol'))throw Error('unexpected-retained-symbol');
    apply(reply.view);
    if(op==='open'&&el('Status').dataset.state==='bridge_fault'){el('Symbol').value=sym;throw Error('open-projection')}
    if(op==='ack'&&el('Status').dataset.state==='no_current_snapshot')el('Status').textContent='Неизвестные исходы отмечены. Это не разрешает новый запрос: допуск проверяется отдельно.';enabled=true}
   catch(error){if(n===rev){if(confirmedReceiptFault)showReceiptFault();else{showBridgeFailure(error);if(!enabled)el('Status').textContent+=' Если связь не открылась, перезагрузи стенд.'}}}
   finally{if(n===rev)el('Refresh').disabled=!enabled||['historical_delivery_unresolved','receipt_fault','closed'].includes(el('Status').dataset.state)}
 }
 el('Symbol').onchange=()=>send('select');el('Refresh').onclick=()=>{if(enabled&&el('Status').dataset.state!=='receipt_fault')return send('refresh')};el('Ack').onclick=()=>{if(enabled&&el('Status').dataset.state!=='receipt_fault')return send('ack')};
 for(const id of ['Layer','Width','Mode'])el(id).onchange=()=>{if(rows.length)render()};
 // The SVG is replaced on render; restore focus to the new equivalent mark
 // for both mouse and keyboard activation. Only local explanation, never GET.
 function markIndex(e){const m=e.target?.closest?.('[data-mark]'),raw=m?.dataset?.mark;
   if(!rows.length||!el('Layer').checked||typeof raw!=='string'||!/^\\d+$/.test(raw))return -1;
   const i=Number(raw);return Number.isSafeInteger(i)&&current[i]?i:-1}
 function activateMark(i,mouse){chosen=i;render(false);const mark=el('Canvas').querySelector?.('[data-mark="'+i+'"]');if(mouse)mark?.focus({preventScroll:true});else mark?.focus()}
 el('Canvas').onclick=e=>{const i=markIndex(e);if(i>=0)activateMark(i,true)};
 el('Canvas').onkeydown=e=>{if(e.key!=='Enter'&&e.key!==' ')return;const i=markIndex(e);if(i<0)return;e.preventDefault();if(!e.repeat)activateMark(i,false)};
 send('open');
 })();</script></html>`
}
module.exports={buildPilot,PIN};
