'use strict';
/* HQ-RDN. Учёт одной разрешённой сделки в имитации. Чистые функции: ни сети, ни часов, ни файлов.

   create(plan) -> state
   step(state, event) -> {state, commands}      прежний state не меняется, commands только новые
   pending(state) -> {send, query}              что ещё не отправлено и о чём спросить (не повторяя отправку)
   report(state) -> {status, position, ...}     net только при доказанном закрытии, иначе null
   dump(state) -> JSONL, restore(text, plan) -> state (локальная реконструкция, не разрешение отправлять).
   Для оценки при обрыве и перезапуске используй inspectRecovery из recovery.js.
   protected — оценка по доставленным событиям модели. Не подтверждение удалённого состояния.

   plan: {permit, side: 1|-1, entry, stop, qty, feePpm, protectMs, priceScale, qtyScale}
     Цены и объёмы целые (масштабы делят только итог). feePpm 1000 = 0.1% за сторону.
     requireTradeId: true для нескольких потоков. Не считать номер доставки идентификатором исполнения.
     protectMs: сколько остаток может быть без принятой защиты до тревоги.
   event: {type, id, t, ...}, t = мс ПОЛУЧЕНИЯ, не убывает. Повтор узнаётся по type+id (t не сравнивается).
     confirmed                                  единственный повод для входа
     early_exit {qty}                           учебный досрочный выход под принятой защитой
     expire                                     срок входа: новых входов нет, остаток лимитки снять
     sent     {command}                         намерение записано ДО отправки
     order    {order, status[, filled]}         accepted | rejected | canceled | unknown;
                                                filled = окончательный исполненный объём, только при canceled
     order    {order, status:'accepted', reconciled:true, remaining}
                                                свежая сверка остатка заявки после unknown, не старый ответ
     fill     {order, qty, price}               id = номер сделки либо передай tradeId для разных каналов
     time                                       ход времени без события
   command: entry | cancel | protect | exit. Номер команды постоянен, он же номер заявки.
     protect ЗАМЕНЯЕТ прежнюю защиту целиком; до принятия новой действует старая.

   Порядок для хозяина: записать событие в журнал -> выполнить команды. Условия тестовые, не правила торговли. */

const {createHash}=require('node:crypto');
// A checkpoint is a complete immutable snapshot, not an append-only stream.
// The ordered manifest catches accidental gaps. The external receipt in
// safe-cut.js separately detects rollback to an older intact snapshot.
const hashLine=e=>createHash('sha256').update(JSON.stringify(e)).digest('hex');
const STATUS = ['accepted', 'rejected', 'canceled', 'unknown'];
const FIELDS = {
  confirmed: [], early_exit: ['qty'], expire: [], time: [], sent: ['command'],
  order: ['order', 'status', 'filled', 'cancel', 'reconciled', 'remaining', 'qty', 'price', 'side', 'reduceOnly'], fill: ['order', 'qty', 'price'],
};
const whole = x => Number.isSafeInteger(x) && x > 0;
const text = x => typeof x === 'string' && x.length > 0;
function need(ok, message) { if (!ok) throw Error(message); }

function create(plan) {
  const { permit, side, entry, stop, qty, feePpm, protectMs, priceScale, qtyScale } = plan;
  need(plan.requireTradeId===undefined || typeof plan.requireTradeId==='boolean','некорректный режим tradeId');
  const binding=plan.account!==undefined||plan.instrument!==undefined;
  if(binding)need([plan.account,plan.instrument].every(v=>text(v)&&v.trim()===v),'неполная привязка');
  need(text(permit), 'нет номера разрешения');
  need(side === 1 || side === -1, 'side: 1 или -1');
  need([entry, stop, qty, priceScale, qtyScale].every(whole), 'цены, объём и масштабы: целые больше нуля');
  need(side * (entry - stop) > 0, 'стоп не с той стороны от входа');
  need(Number.isSafeInteger(feePpm) && feePpm >= 0 && feePpm < 1e6, 'feePpm: целое от 0');
  need(Number.isSafeInteger(protectMs) && protectMs >= 0, 'protectMs: целое от 0');
  return {
    plan: { permit, side, entry, stop, qty, feePpm, protectMs, priceScale, qtyScale,
      ...(binding ? {account:plan.account,instrument:plan.instrument}:{}),
      ...(plan.requireTradeId ? { requireTradeId:true } : {}) },
    t: 0, journal: [], seen: {}, orders: [], commands: [], alarms: [],
    expired: false, conflict: false, failed: false, stuck: false, active: null, protectFloor: 0, bareSince: null,
  };
}

const find = (s, id) => s.orders.find(o => o.id === id);
const entryOf = s => s.orders.find(o => o.kind === 'entry');
const exits = s => s.orders.filter(o => o.kind !== 'entry');
const last = (s, kind) => s.orders.filter(o => o.kind === kind).at(-1);
const filled = o => o.fills.reduce((sum, [q]) => sum + q, 0);
// Окончательный объём из ответа биржи достовернее ленты: сделка могла ещё не дойти.
const done = o => Math.max(filled(o), o.total ?? 0);
const left = o => o.qty - done(o);
const final = o => o.status === 'rejected' || o.total !== null || filled(o) === o.qty;
const missing = s => s.orders.some(o => o.total !== null && o.total > filled(o));
const exposure = s => s.orders.reduce((sum, o) => sum + (o.kind === 'entry' ? 1 : -1) * done(o), 0);
const uncertain = s => s.orders.some(o => o.status === 'unknown' && !final(o) &&
  (o.kind !== 'protect' || o.n >= s.protectFloor));
const covered = s => !s.conflict && !uncertain(s) && s.active ? Math.min(exposure(s), left(find(s, s.active))) : 0;

function alarm(s, code, ref) {
  if (!s.alarms.some(a => a.code === code && a.ref === ref)) s.alarms.push({ t: s.t, code, ref });
}
function clash(s, code, ref) { s.conflict = true; alarm(s, code, ref); }

function command(s, kind, qty) {
  const { permit, side, entry, stop } = s.plan;
  if (kind === 'cancel') {
    s.commands.push({ id: `${permit}:cancel`, kind, order: entryOf(s).id, sent: false });
    return;
  }
  const n = s.orders.filter(o => o.kind === kind).length + 1;
  const id = kind === 'entry' ? `${permit}:entry` : `${permit}:${kind}:${n}`;
  s.orders.push({ id, kind, n, qty, status: 'new', total: null, fills: [] });
  s.commands.push({
    id, kind, side: kind === 'entry' ? side : -side, qty,
    price: { entry, protect: stop, exit: null }[kind], reduceOnly: kind !== 'entry', sent: false,
  });
}

// Номер принятой замены сохраняется и после её отмены. Старые сообщения
// могут уточнить исполнения, но уже не доказывают действие прежнего стопа.
function advance(s, o) {
  if (o.kind === 'protect' && o.n > s.protectFloor) {
    s.protectFloor = o.n;
    s.active = null;
  }
}

function accept(s, o, reconciled = false) {
  if (o.status === 'unknown' && !reconciled) return;
  o.status = 'accepted';
  advance(s, o);
  if (o.kind === 'protect' && o.n === s.protectFloor) s.active = o.id;
}

function onOrder(s, e) {
  const o = find(s, e.order);
  if (!o) return clash(s, 'unknown_order', e.order);
  const closed = ['rejected', 'canceled'].includes(o.status);
  if (e.status === 'unknown') {
    if (!closed && !final(o)) {
      if (s.active === o.id) s.active = null;
      o.status = 'unknown';
      alarm(s, 'unknown', o.id);
    }
    return;
  }
  if (e.status === 'accepted') {
    const request = s.commands.find(c => c.id === o.id);
    if (['qty','price','side','reduceOnly'].some(k => Object.hasOwn(e,k) && e[k] !== request[k]) ||
        (e.remaining !== undefined && e.remaining !== left(o)))
      return clash(s, 'snapshot_mismatch', o.id);
    if (e.reconciled && closed)
      return clash(s, 'snapshot_mismatch', o.id);
    if (!closed) accept(s, o, e.reconciled);
    return;
  }
  if (e.status === 'rejected' && filled(o)) return clash(s, 'reject_after_fill', o.id);
  if (e.filled !== undefined) {
    const extra = Math.max(e.filled - done(o), 0);
    if (e.filled > o.qty || e.filled < filled(o) || (o.total !== null && o.total !== e.filled) ||
        o.status === 'rejected' && e.filled || o.kind !== 'entry' && extra > exposure(s))
      return clash(s, 'bad_total', o.id);
    o.total = e.filled;
  }
  if (closed) return;
  if (e.status === 'canceled') advance(s, o);
  o.status = e.status;
  if (o.kind === 'entry') { if (e.status === 'rejected') alarm(s, 'entry_rejected', o.id); return; }
  const complete = left(o) === 0;
  if (s.active === o.id && !complete) s.active = null;
  if (complete || exposure(s) === 0) return;
  if (o.kind === 'exit') {
    if (!o.early) s.stuck = true;
    alarm(s, 'exit_failed', o.id);
  }
  // Отмена старой защиты после выпуска новой обычна. Отказ последней версии уже требует выхода.
  else if (o === last(s, 'protect')) { s.failed = true; alarm(s, 'protection_failed', o.id); }
}

function onFill(s, e) {
  const o = find(s, e.order), { side, entry } = s.plan;
  if (!o) return clash(s, 'unknown_order', e.order);
  const extra = Math.max(filled(o) + e.qty - done(o), 0);
  if (o.status === 'rejected') return clash(s, 'fill_after_reject', o.id);
  if (filled(o) + e.qty > (o.total ?? o.qty)) return clash(s, 'overfill', o.id);
  if (o.kind === 'entry' && side * (entry - e.price) < 0) return clash(s, 'worse_than_limit', o.id);
  if (o.kind !== 'entry' && extra > exposure(s)) return clash(s, 'flip', o.id);
  o.fills.push([e.qty, e.price]);
  advance(s, o);
  if (o.status !== 'canceled') accept(s, o);           // исполнение доказывает, что заявка была принята
}

// Offline only. A discretionary exit cannot remove a stop, double a pending exit
// or rely on a still-increasing entry. Any later size change invalidates an
// unsent discretionary command. Already sent orders remain reduce-only.
function safeEarly(s, qty) {
  const entry = entryOf(s), open = exposure(s);
  return entry && final(entry) && !s.failed && !s.stuck && !s.conflict &&
    !missing(s) && !uncertain(s) && qty <= open && covered(s) === open &&
    s.active === last(s, 'protect')?.id && s.commands.some(c=>c.id===s.active && c.sent);
}
function early(s,e) {
  if (!safeEarly(s,e.qty) || exits(s).some(o=>o.kind==='exit' && !final(o))) {
    alarm(s,'early_exit_blocked',e.id);
    return;
  }
  command(s,'exit',e.qty);
  const o=last(s,'exit');
  o.early=true;
  o.atSize=exposure(s);
}

function decide(s) {
  const open = exposure(s), entry = entryOf(s);
  for (const o of exits(s)) {
    if (!o.early || o.status!=='new' || s.commands.find(c=>c.id===o.id).sent) continue;
    if (o.atSize!==open || !safeEarly(s,o.qty)) {
      o.status='canceled';
      o.total=0;
      alarm(s,'early_exit_superseded',o.id);
    }
  }
  const stopEntry = s.expired || s.failed || s.conflict || exits(s).some(o => done(o) > 0);
  if (entry && !final(entry) && stopEntry && !s.commands.some(c => c.kind === 'cancel')) command(s, 'cancel');
  // Only a known final loss of protection permits one model replacement.
  // A pending exit is not coverage. All exits/stops require reduce-only.
  const lastStop=last(s,'protect');
  // Resize only unsent intents. Never change or resend an in-flight order.
  if (s.failed && open>0) {
    let needed=open-exits(s).filter(o=>o.kind==='exit' && !final(o) && o.status!=='new')
      .reduce((n,o)=>n+left(o),0);
    // For a bound plan merge only unissued emergency suggestions after all
    // sent exits are final. An issued command can never be resized or merged.
    const merge=s.plan.account && exits(s).filter(o=>o.kind==='exit' && !o.early &&
      !final(o)&&o.status==='new'&&!s.commands.find(c=>c.id===o.id).sent);
    if(merge?.length && merge.reduce((n,o)=>n+o.qty,0)!==needed &&
       !exits(s).some(o=>o.kind==='exit'&&!final(o)&&s.commands.find(c=>c.id===o.id).sent)){
      for(const o of merge){o.status='canceled';o.total=0;o.superseded=true;}
    }
    for(const o of exits(s)){
      if(o.status!=='new') continue;
      const issued=s.commands.find(c=>c.id===o.id).sent;
      if(o.kind==='exit' && (issued || o.qty<=needed)){ needed-=o.qty; continue; }
      if(issued || (o.kind==='protect' && (!o.repair || o.qty===open))) continue;
      o.status='canceled'; o.total=0; o.superseded=true;
    }
  }
  // In this simulation only, confirmed loss plus an unknown REDUCE-ONLY
  // exit may propose one stop on the last known upper bound. Never do this
  // for an unknown entry or ambiguous stop. No size is certified until reconciled.
  const unknownOther=s.orders.some(o=>o.status==='unknown' && !final(o) && o.kind!=='exit');
  if (s.failed && open>covered(s) && !s.conflict && !unknownOther && !missing(s) &&
      lastStop && final(lastStop) && (!lastStop.repair || lastStop.superseded)) {
    command(s,'protect',open);
    last(s,'protect').repair=true;
  }
  if (open > 0 && !s.stuck && !s.conflict && !uncertain(s)) {
    if (s.failed) {
      const going = s.orders.filter(o => o.kind === 'exit' && !final(o)).reduce((sum, o) => sum + left(o), 0);
      if (open > going) command(s, 'exit', open - going);
    } else {
      const p = last(s, 'protect');
      if (!p || ['rejected', 'canceled'].includes(p.status) || left(p) !== open) command(s, 'protect', open);
    }
  }
  if (open > covered(s)) {
    s.bareSince ??= s.t;
    if (s.stuck || (last(s,'protect')?.repair && final(last(s,'protect'))))
      alarm(s,'manual_review',s.plan.permit);
    if (s.t - s.bareSince > s.plan.protectMs) alarm(s, 'unprotected', String(s.bareSince));
  } else s.bareSince = null;
}

function step(state, event) {
  need(!state.legacy,'журнал старой версии доступен только для анализа');
  need(event && Object.hasOwn(FIELDS, event.type), 'неизвестный тип события');
  need(text(event.id) && whole(event.t), 'у события нет id или t');
  const e = { type: event.type, id: event.id, t: event.t };
  // In the scope of this single instrument, normalize transport IDs before deduplication.
  if (e.type === 'fill' && event.tradeId !== undefined) {
    const valid=text(event.tradeId) && event.tradeId===event.tradeId.trim();
    if (valid) {
      e.id = event.tradeId;
      if (state.plan.requireTradeId) e.tradeId=event.tradeId;
    } else need(state.plan.requireTradeId,'нет номера сделки');
  }
  for (const f of FIELDS[e.type]) if (event[f] !== undefined) e[f] = event[f];
  if (e.type === 'early_exit') need(whole(e.qty), 'неверный объём раннего выхода');
  if (e.type === 'fill') need(text(e.order) && whole(e.qty) && whole(e.price), 'неверное исполнение');
  if (e.type === 'order') {
    if(e.cancel!==undefined)e.cancel=structuredClone(e.cancel);
    need(text(e.order) && STATUS.includes(e.status), 'неверный статус заявки');
    if (e.reconciled !== undefined)
      need(e.reconciled === true && e.status === 'accepted' &&
        Number.isSafeInteger(e.remaining) && e.remaining > 0, 'неверная сверка защиты');
    need(e.filled === undefined || e.status === 'canceled' && Number.isSafeInteger(e.filled) && e.filled >= 0,
      'filled: целое от 0 и только при canceled');
  }
  if (e.type === 'sent') need(state.commands.some(c => c.id === e.command), 'нет такой команды');

  const key = `${e.type}:${e.id}`, body = JSON.stringify({ ...e, t: 0 });
  const known = Object.hasOwn(state.seen, key);
  if (known && state.seen[key] === body) {
    // A repeated unknown after a new positive answer may be either a late
    // duplicate or a producer reusing IDs after a crash. Do not promise cover.
    if (e.type==='order' && e.status==='unknown' && e.t>=state.t &&
        find(state,e.order)?.status==='accepted') {
      const s=structuredClone(state);
      s.t=e.t;
      s.journal.push(e);
      clash(s,'ambiguous_status_id',e.order);
      return {state:s,commands:[]};
    }
    return { state, commands: [] };
  }
  if (state.incomplete && state.incomplete[state.journal.length]!==hashLine(e))
    return {state,commands:[]};
  need(e.t >= state.t, 'время получения идёт назад');

  const s = structuredClone(state), before = s.commands.length;
  // Остаток мог пробыть без защиты дольше предела к моменту, когда пришло это событие.
  s.t = e.t;
  if (s.bareSince !== null && s.t - s.bareSince > s.plan.protectMs) alarm(s, 'unprotected', String(s.bareSince));
  s.journal.push(e);
  if (known) clash(s, 'same_id_other_data', key);
  else {
    s.seen[key] = body;
    if (e.type === 'expire') s.expired = true;
    else if (e.type === 'early_exit') early(s,e);
    else if (e.type === 'sent') {
      const o=find(s,e.command);
      if (o?.superseded) clash(s,'stale_superseded_send',o.id);
      else if (o?.early && !pending(s).send.some(c=>c.id===o.id)) clash(s,'stale_early_send',o.id);
      else s.commands.find(c => c.id === e.command).sent = true;
    }
    else if (e.type === 'order') onOrder(s, e);
    else if (e.type === 'fill' && state.plan.requireTradeId && !e.tradeId)
      clash(s,'missing_trade_id',e.id);
    else if (e.type === 'fill') onFill(s, e);
    else if (e.type === 'confirmed' && !entryOf(s) && !s.expired && !s.conflict) command(s, 'entry', s.plan.qty);
  }
  decide(s);
  if (state.incomplete) {
    if (s.journal.length===state.incomplete.length) delete s.incomplete;
    return {state:s,commands:[]};
  }
  return { state: s, commands: structuredClone(s.commands.slice(before)) };
}

function pending(s) {
  if (s.incomplete || s.legacy || s.conflict) return {send:[],query:s.orders.map(o=>o.id),
    review:['position','orders','trades']};
  const send = [], query = new Set(), entry = entryOf(s);
  const cancel = s.commands.some(c => c.kind === 'cancel');
  for (const c of s.commands) {
    const o = find(s, c.kind === 'cancel' ? c.order : c.id);
    if (final(o) || o.status === 'canceled' && c.kind !== 'entry') continue;
    if (c.kind === 'cancel') { if (c.sent) query.add(o.id); else send.push({ ...c }); continue; }
    if (c.sent && o.status !== 'accepted' || ['unknown', 'canceled'].includes(o.status)) { query.add(o.id); continue; }
    const stale = o === entry ? cancel : exposure(s) === 0 ||
      o.kind === 'protect' && ((s.failed && !o.repair) || o !== last(s, 'protect')) ||
      o.kind !== 'entry' && c.qty > exposure(s);
    if (o.status === 'new' && !stale && (!uncertain(s) ||
        (o.repair && !s.orders.some(x=>x.status==='unknown' && !final(x) && x.kind!=='exit'))))
      send.push({ ...c });
  }
  const gap = exposure(s)>covered(s);
  if (gap && (s.failed || s.stuck || (!send.length && !query.size))) {
    for (const o of exits(s)) if (o.status==='accepted' || o.status==='unknown' ||
        o.status==='canceled' && !final(o)) query.add(o.id);
    if(!query.size && !send.length && entry)query.add(entry.id);
    return {send,query:[...query],review:['position','orders','trades']};
  }
  return { send, query: [...query] };
}

function report(s) {
  const entry = entryOf(s), open = exposure(s), { side, feePpm, priceScale, qtyScale } = s.plan;
  let status;
  if (s.incomplete || s.legacy || s.conflict || missing(s) || uncertain(s)) status = 'unreconciled';
  else if (open > 0) status = 'open';
  else if (!entry) status = s.expired ? 'no_entry' : 'waiting';
  else if (!final(entry)) status = done(entry) ? 'flat_entry_unconfirmed' : 'entry_pending';
  else status = done(entry) ? 'closed' : 'no_entry';
  const cash = o => o.fills.reduce((sum, [q, p]) => sum + BigInt(q) * BigInt(p), 0n);
  const bought = entry ? cash(entry) : 0n, sold = exits(s).reduce((sum, o) => sum + cash(o), 0n);
  const gross = BigInt(side) * (sold - bought) * 1000000n, fees = (bought + sold) * BigInt(feePpm);
  const money = x => Number(x) / (1e6 * priceScale * qtyScale), proven = status === 'closed';
  // A reported fill contradicting a definitive refusal invalidates even a locally flat position.
  const disputed = s.legacy || s.incomplete || s.alarms.some(a =>
    a.code === 'fill_after_reject' || a.code === 'missing_trade_id' || (a.code === 'overfill' && a.ref===entry?.id));
  return {
    status, position: disputed ? null : side * open / qtyScale, protected: disputed ? 0 : covered(s) / qtyScale,
    entered: (entry ? done(entry) : 0) / qtyScale, exited: exits(s).reduce((sum, o) => sum + done(o), 0) / qtyScale,
    fees: money(fees), gross: proven ? money(gross) : null, net: proven ? money(gross - fees) : null,
    entries: s.commands.filter(c => c.kind === 'entry').length, alarms: structuredClone(s.alarms),
  };
}

function dump(s) {
  need(!s.legacy,'журнал старой версии доступен только для анализа');
  const manifest=s.incomplete || s.journal.map(hashLine);
  return [{format:'rdn-ledger-2',plan:s.plan,manifest}, ...s.journal].map(x => JSON.stringify(x) + '\n').join('');
}

function restore(journal, plan) {
  const lines = journal.split('\n');
  lines.pop();                                         // без перевода строки запись не завершена: обрыв при записи
  need(lines.length, 'журнал пуст');
  const [head, ...events] = lines.map((line, i) => {
    try { return JSON.parse(line); } catch { throw Error(`журнал повреждён, строка ${i + 1}`); }
  });
  const legacy=head?.format==='rdn-ledger-1';
  need(legacy || head?.format==='rdn-ledger-2','неизвестный формат журнала');
  if (!legacy) {
    const a=head.manifest;
    need(Array.isArray(a) && events.length<=a.length &&
      a.every(h=>typeof h==='string' && /^[a-f0-9]{64}$/.test(h)) &&
      events.every((e,i)=>hashLine(e)===a[i]), 'журнал повреждён: состав или порядок записей');
  }
  const s = create(plan);
  need(JSON.stringify(create(head.plan).plan) === JSON.stringify(s.plan), 'журнал от другой версии плана');
  const result=events.reduce((x,e)=>step(x,e).state,s);
  if(legacy) result.legacy=true;
  else {
    need(events.length===result.journal.length,'журнал повреждён: повтор события');
    if(events.length<head.manifest.length) result.incomplete=head.manifest;
  }
  return result;
}

module.exports = { create, step, pending, report, dump, restore };
