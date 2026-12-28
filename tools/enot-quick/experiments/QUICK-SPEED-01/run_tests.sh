#!/bin/bash
# Независимые группы тестов идут одновременно, у каждой свои временные папки.
cd "$(dirname "$0")" || exit 2
L=$(mktemp -d); bad=0; pids=()
G=("test_links.Meaning" "test_links.Sync test_links.Verdict test_links.Books test_links.Account" "test_reader.Flow test_reader.Forecast" test_reader.Refusals test_reader.Queue test_frames)
for i in "${!G[@]}"; do timeout 300 python3 -B -m unittest ${G[$i]} >"$L/$i" 2>&1 & pids+=($!); done
for i in "${!G[@]}"; do wait "${pids[$i]}" || { bad=1; echo "ПРОВАЛ · ${G[$i]}"; grep -vE '^(Codex|Claude Code) ·|^Запуск' "$L/$i" | tail -40; }; echo "${G[$i]} · $(grep -E '^Ran' "$L/$i")"; done
exit $bad
