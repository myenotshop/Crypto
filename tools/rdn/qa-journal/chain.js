'use strict';
/* Образец рекомендуемой защиты, не готовый модуль: номер строки и хеш предыдущей.
   anchor {seq, hash} хранится отдельно и записывается после журнала, но ДО отправки заявки.
   Журнал длиннее якоря допустим (обрыв между двумя записями), короче — нет. */
const { createHash } = require('node:crypto');
const hash = (seq, prev, body) => createHash('sha256').update(`${seq}\n${prev}\n${body}`).digest('hex');

function seal(text) {
  let prev = '';
  const lines = text.split('\n').slice(0, -1).map((body, seq) => {
    prev = hash(seq, prev, body);
    return JSON.stringify([seq, prev, body]) + '\n';
  });
  return { text: lines.join(''), anchor: { seq: lines.length - 1, hash: prev } };
}

function open(text, anchor) {
  const no = reason => ({ ok: false, reason });
  if (!text.endsWith('\n')) return no('torn');
  let prev = '';
  const hashes = [], bodies = [];
  for (const [i, line] of text.split('\n').slice(0, -1).entries()) {
    let row;
    try { row = JSON.parse(line); } catch { return no('json'); }
    if (!Array.isArray(row) || row[0] !== i || row[1] !== hash(i, prev, row[2])) return no('chain');
    hashes.push(prev = row[1]);
    bodies.push(row[2] + '\n');
  }
  if (anchor && hashes[anchor.seq] !== anchor.hash) return no('anchor');
  return { ok: true, text: bodies.join('') };
}
module.exports = { seal, open };
