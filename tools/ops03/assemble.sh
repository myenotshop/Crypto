#!/bin/sh
# sh tools/ops03/assemble.sh НОВАЯ_ПАПКА [версия OPS03] — собрать Данные, EVAL03 и OPS03 для проверки. Ветки не трогает, ничего не отправляет.
# Сначала: git fetch origin claude/enot-core-data-copy codex/hq19-data01-review-20270101 claude/enot-hq19-data-6
set -eu
repo=$(git rev-parse --show-toplevel); to=${1:?Нужна новая папка}; ours=$(git rev-parse "${2:-HEAD}")
data=85c825258293c435228e55072e62d3170d7d9084
[ ! -e "$to" ] || { echo 'Папка уже есть.'; exit 1; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
git -C "$repo" archive "$data" tools/hq19/transfer tools/hq19/data01_review | tar -x -C "$tmp"
t=$tmp/tools/hq19
git -C "$repo" worktree add -q --detach "$to" 533eb5a4a9785426595f27ad557ca9557af7a7df; cd "$to"
git diff --binary e117a22aabfd60d1fc608e196dbaa5ba7c1a0067 82a6f971a3bdd34f5323624e403873701d992831 -- screener | git apply
git apply "$t/transfer/data6.patch"; cp "$t/transfer/exam.json" "$t/transfer/progress.json" screener/core/
sha256sum -c --quiet "$t/transfer/files.sha256"
cp "$t/data01_review/test_data01_extra.py" screener/core/
# check.cjs и Enot.html меняли обе линии: первый правим здесь, второй собираем.
git diff --binary 0285e64b "$ours" -- screener ':!screener/core/Enot.html' ':!screener/core/check.cjs' | git apply
git show "$ours:screener/core/check.cjs" > screener/core/check.cjs
python3 -I - <<'P'
p='screener/core/check.cjs';s=open(p,encoding='utf8').read()
for a,b in (("'memory.test.js'","'memory.test.js','exam.test.js','data01.test.js'"),("'test_candles'","'test_candles','test_data01','test_turnover','test_data01_extra'")):
    assert s.count(a)==1,a; s=s.replace(a,b)
open(p,'w',encoding='utf8').write(s)
P
cd screener/core; node build.cjs; echo 'Собрано. Дальше: node check.cjs, одним, без соседних прогонов.'
