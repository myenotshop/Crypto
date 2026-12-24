'use strict';
/* Счёт заводят в подключении A, кнопку жмут в подключении B, открытом раньше и ещё не читавшем этот счёт.
   В момент нажатия третий процесс пишет в базу (EXCLUSIVE). SRC=папка с кодом  node second.js   код 0: запрет сохранён, 1: нет. Всё синтетическое. */
const fs = require('node:fs'), os = require('node:os'), path = require('node:path'), { DatabaseSync } = require('node:sqlite');
const from = f => require(path.resolve(process.env.SRC, f)), { open } = from('auto-a.js'), { sample } = from('auto-case.js');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'p3b-')), con = f => open(f, { simulatedRetry: 'A1' });
for (const mode of ['pause', 'takeover']) for (const read of [false, true]) {
  const file = path.join(dir, mode + read), b = con(file), a = con(file), x = sample();
  a.enroll(x.binding, x.plan); a.observe(x.plan.permit, 0, x.log, x.scope, x.packets);
  if (read) b.controlState(x.plan.account);
  const lock = new DatabaseSync(file); lock.exec('BEGIN EXCLUSIVE'); const k = b.control(x.plan.account, mode); lock.exec('ROLLBACK'); lock.close();
  const s = a.controlState(x.plan.account), first = a.claim(x.request).decision, ok = s.blockNew === true && first === (mode === 'pause' ? 'simulate_once' : 'hold');
  console.log(`${ok ? 'верно ' : 'ОШИБКА'} ${mode}, B ${read ? 'уже читал счёт' : 'счёт ещё не читал'} | saved ${k.saved}, запасной запрет ${k.inhibitRecorded}, вход ${s.blockNew ? 'закрыт' : 'открыт'}, первая ${first}`);
  if (!ok) process.exitCode = 1; a.close(); b.close();
}
fs.rmSync(dir, { recursive: true });
