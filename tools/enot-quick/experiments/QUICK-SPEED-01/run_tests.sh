#!/bin/bash
# Независимые группы тестов идут одновременно, у каждой свои временные папки.
cd "$(dirname "$0")" || exit 2
L=$(mktemp -d); bad=0; pids=()
G=("test_links.Meaning" "test_links.Sync test_links.Verdict test_links.Books test_links.Account test_links.Search test_links.RealReply test_links.Evidence" "test_reader.Flow test_reader.Forecast" test_reader.Refusals test_reader.Queue test_frames)
for i in "${!G[@]}"; do timeout 300 python3 -B -m unittest ${G[$i]} >"$L/$i" 2>&1 & pids+=($!); done
for i in "${!G[@]}"; do wait "${pids[$i]}" || { bad=1; echo "ПРОВАЛ · ${G[$i]}"; grep -vE '^(Codex|Claude Code) ·|^Запуск' "$L/$i" | tail -40; }; echo "${G[$i]} · $(grep -E '^Ran' "$L/$i")"; done
# Новый класс не должен остаться без запуска.
ran=$(cat "$L"/* | sed -nE 's/^Ran ([0-9]+) .*/\1/p' | paste -sd+ | bc)
all=$(python3 -B -c "import unittest;print(unittest.TestLoader().loadTestsFromNames(['test_links','test_reader','test_frames']).countTestCases())")
echo "Всего выполнено $ran из $all"; [ "$ran" = "$all" ] || bad=1
exit $bad
