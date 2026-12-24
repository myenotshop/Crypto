'use strict';
/* Что стоит ожидание с остатком без стопа. НАСТОЯЩИЕ M5 Binance USD-M, BTCUSDT и ETHUSDT, январь 2025. Сбой СИНТЕТИЧЕСКИЙ:
   он поставлен на открытие каждой свечи, для лонга и шорта. DATA=папка с двумя zip из ветки bt-level-02   node wait.js
   А1 закрывает остаток по цене открытия; без А1 остаток висит k свечей, решение по цене открытия через k свечей.
   Числа в базисных пунктах (0,01 %), плюс = ожидание хуже для позиции. */
const fs = require('node:fs'), path = require('node:path'), zlib = require('node:zlib'), crypto = require('node:crypto');
const market = require('../auto-a/prices.json').symbols, out = {};
function unzip(b) {                                       // один файл в архиве, размер берём из центрального каталога
  const end = b.lastIndexOf(Buffer.from('504b0506', 'hex')), dir = b.readUInt32LE(end + 16), size = b.readUInt32LE(dir + 20), at = b.readUInt32LE(dir + 42);
  return zlib.inflateRawSync(b.subarray(at + 30 + b.readUInt16LE(at + 26) + b.readUInt16LE(at + 28)).subarray(0, size)).toString();
}
const q = (a, p) => +a[Math.min(a.length - 1, Math.floor(p * a.length))].toFixed(1);
for (const [symbol, m] of Object.entries(market)) {
  const raw = fs.readFileSync(path.join(process.env.DATA, m.file));
  if (crypto.createHash('sha256').update(raw).digest('hex') !== m.sha256) throw Error(`${m.file}: не тот архив`);
  const c = unzip(raw).trim().split('\n').slice(1).map(l => l.split(',').slice(0, 5).map(Number));
  if (c.length !== 8928 || c.some((x, i) => i && x[0] - c[i - 1][0] !== 300000)) throw Error('пропуски в свечах');
  for (const k of [1, 3, 12]) {
    const move = [], worst = [];
    for (let i = 0; i + 12 < c.length; i++) for (const side of [1, -1]) {
      const p = c[i][1], w = c.slice(i, i + k);
      move.push(-side * (c[i + k][1] / p - 1) * 1e4);
      worst.push(side > 0 ? (1 - Math.min(...w.map(x => x[3])) / p) * 1e4 : (Math.max(...w.map(x => x[2])) / p - 1) * 1e4);
    }
    move.sort((a, b) => a - b); worst.sort((a, b) => a - b);
    (out[symbol] ??= {})[`${k * 5} мин`] = { cases: move.length, mean: +(move.reduce((a, b) => a + b, 0) / move.length).toFixed(1) || 0, p95: q(move, .95), p99: q(move, .99), max: q(move, 1), worst_inside_median: q(worst, .5), worst_inside_p99: q(worst, .99) };
  }
}
console.log(JSON.stringify(out, null, 1));
