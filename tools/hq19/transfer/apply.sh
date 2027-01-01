#!/bin/sh
# sh apply.sh ПАПКА — собрать проверенный набор в новой папке. Ветки не трогает, ничего не отправляет.
# Нужны коммиты 533eb5a4 и 82a6f971 в локальном Git: git fetch origin claude/enot-core-data-copy codex/hq19-data01-review-20270101
set -eu
here=$(cd "$(dirname "$0")" && pwd)
[ $# = 1 ] && [ ! -e "$1" ] || { echo 'Нужна новая папка.'; exit 1; }
git -C "$here" worktree add -q --detach "$1" 533eb5a4a9785426595f27ad557ca9557af7a7df
cd "$1"
git -C "$here" diff --binary e117a22aabfd60d1fc608e196dbaa5ba7c1a0067 82a6f971a3bdd34f5323624e403873701d992831 -- :/screener | git apply
git apply "$here/data6.patch"
cp "$here/exam.json" "$here/progress.json" screener/core/
sha256sum -c --quiet "$here/files.sha256"
cd screener/core && node build.cjs && echo 'Собрано. Дальше: node check.cjs'
