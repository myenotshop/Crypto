#!/usr/bin/env node
'use strict';
// node cli.cjs вход.json [--out выход.json] [--text]
// Вход «-» читается из стандартного ввода.
// Код выхода: 0 — счёт выполнен, что бы он ни нашёл; 2 — вход неверен; 1 — файл не прочитан или неверный вызов.
// От находок код выхода не зависит: это не зачёт.

const fs = require('node:fs');
const { analyze, summarize, ResidualError } = require('./residual.cjs');

const USAGE = 'node cli.cjs вход.json [--out выход.json] [--text]\n';

function main(argv) {
  let file = null;
  let out = null;
  let text = false;
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--text') text = true;
    else if (a === '--out' && argv[i + 1]) out = argv[++i];
    else if (a === '-' || !a.startsWith('-')) {
      if (file !== null) { process.stderr.write(USAGE); return 1; }
      file = a;
    } else { process.stderr.write(USAGE); return 1; }
  }
  if (file === null) { process.stderr.write(USAGE); return 1; }

  let input;
  try {
    input = JSON.parse(fs.readFileSync(file === '-' ? 0 : file, 'utf8').replace(/^\uFEFF/, ''));
  } catch (e) {
    process.stderr.write(`вход не прочитан: ${e.message}\n`);
    return 1;
  }

  let result;
  try {
    result = analyze(input);
  } catch (e) {
    if (!(e instanceof ResidualError)) throw e;
    process.stderr.write(`ошибка входа [${e.code}] ${e.message}\n`);
    return 2;
  }

  const body = text ? summarize(result) : JSON.stringify(result, null, 2) + '\n';
  if (out) fs.writeFileSync(out, body);
  else process.stdout.write(body);
  return 0;
}

process.exitCode = main(process.argv.slice(2));
