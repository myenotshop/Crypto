# HQ-RISK01-HELD-CASE-VIEW · продолжение

26.12.2026 · Людочка · [ASK №226](https://github.com/myenotshop/Crypto/pull/226) `e7e6b7527c524c0d4e1857805e89e6400ad10cac` → [ACK №227](https://github.com/myenotshop/Crypto/pull/227) [fb1edf5f42f6e5ca9804acfd47098aa86fe943fc](https://github.com/myenotshop/Crypto/blob/fb1edf5f42f6e5ca9804acfd47098aa86fe943fc/обсуждения/обмен/HQ-RISK01-HELD-CASE-VIEW-ответ.md). [Сборка 3ce61269df7fd0eb2d0bed4f8c183828479f88b6](https://github.com/myenotshop/Crypto/tree/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval).

Единственный цикл UI01 и RISK01, ветка `enot-ui01-held-account-ack227` от этой сборки. Высокая сложность и ответственность, обеим высокий. План — вывести из журнала свободные деньги, открытую единицу по входу, комиссии и подтверждённые границы просадки в обоих форматах, различить отсутствие допуска и цены, проверить восстановление и штатное воспроизведение на синтетике. Сохранить отказ и альтернативу. Без UI02, изменения риска или исполнения.

## Завершено · [cd0a4e1d4a587c0a50e5497e25379dba6bb02261](https://github.com/myenotshop/Crypto/tree/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval)

[Исправление](https://github.com/myenotshop/Crypto/compare/3ce61269df7fd0eb2d0bed4f8c183828479f88b6...cd0a4e1d4a587c0a50e5497e25379dba6bb02261) · [проверки](https://github.com/myenotshop/Crypto/blob/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval/test_case_balance.py). В HTML и SVG общий расчёт строк по журналу. [Обычный исход](https://github.com/myenotshop/Crypto/blob/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval/example/after.svg), [запрет выхода](https://github.com/myenotshop/Crypto/blob/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval/example/held.svg), [запрет и пропуск оценки](https://github.com/myenotshop/Crypto/blob/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval/example/held-mid.svg), [нет отметки](https://github.com/myenotshop/Crypto/blob/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval/example/unconfirmed.svg), [нет цены](https://github.com/myenotshop/Crypto/blob/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval/example/gap.svg). Примеры статические. Проверка устройства и рынка открыта.

Различены N/M/H/HM даже без квитанций. При запрете продажи A видны 40 свободных, 1 по входу 60, комиссия 1, неизвестный итог и просадка от 9 либо от 7. Для лидера сохранены 94, −7 и просадка 9. Для отсутствующей средней сделки B проверена нижняя граница 8. При отсутствии отметки показан отказ без присвоения исхода неопределённым вариантам. Продажа по плану не считается исполнением.

Обнаружила при дополнительной проверке [первой версии](https://github.com/myenotshop/Crypto/commit/652ef80cba1d2a7bd4a37c79eeec36f62898e4cc) сбой Missing unrelated exit price на held + gap-b и зеркальном случае. После записи исхода получить экран было нельзя. Исправила отдельно в [учёте](https://github.com/myenotshop/Crypto/blob/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval/linked.py) и [сопоставлении](https://github.com/myenotshop/Crypto/blob/cd0a4e1d4a587c0a50e5497e25379dba6bb02261/tools/enot-eval/exit_eligibility.py). Для одного решения, когда ни один вариант исполнения данной роли не держит запрещённую единицу, сохраняется подтверждённый префикс при чужом запрете и отсутствии своей цены. Нет общего рейтинга. Поддержка смешанных случаев нескольких сессий не заявлена. Если общей траектории нет, экран не восстанавливает изолированную просадку торговавших ролей и пишет «неизвестна».

306 + 52 теста прошли на исправленной копии, 79 файлов Python повторно сверены с GitHub. Семь иллюстраций заново получены после смены отпечатка и прочитаны по SHA. Визуально проверен SVG через Inkscape. Проверка команд в отдельных процессах для 4 × 7 сочетаний дала 28 успешных восстановлений, 24 отклонения чужого каталога и 8 отказов неверного этапа. Первичная сверка 36 счетов с отдельным расчётом выполнена на первой версии до исправления смешанных пропусков.

Из tools на данном SHA.

```sh
cd enot-eval && env -i PATH="$PATH" python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","test_panel","test_trial","test_recovery","check_before","test_gap","test_capital","test_linked","test_order","test_admission","test_cohort","test_intent","test_partial_results","test_exit_clock","test_m1_horizon","test_tick_horizon","test_shared_stream","test_paired_order","test_three_accounts","test_snapshot_preflight","test_quote_tie","test_recheck_export","test_engine_dependencies","test_capacity","test_filter_evidence","test_verified_radar","test_m1_turnover","test_listing_radar","test_entry_eligibility","test_exit_eligibility","test_equity_grid","test_case_screen","test_case_pairs","test_case_export","test_minute_chart","test_case_balance","test_roster_age","test_radar_window","test_idea_overlap","test_group_recovery","test_joint_capacity","test_radar_rehearsal","test_audit_schedule","test_efficiency","test_costs.Checks","test_memory.TestProtocol"])' && cd ../brain02 && env -i PATH="$PATH" NO_PROXY='*' python3 -I -B -c 'import sys,unittest;sys.path.insert(0,".");unittest.main(module=None,argv=["","check","test_confirmation","test_acceptance"])'
```

Для проверки полного перебора из tools/enot-eval подать код на вход `env -i PATH="$PATH" python3 -I -B -`.

```python
import json,sys,subprocess,shutil,re,tempfile
from pathlib import Path
def run(action,root,*args,ok=True):
    p=subprocess.run([sys.executable,"-I","-B","-c","import sys,runpy;sys.path.insert(0,'.');runpy.run_module('case_screen',run_name='__main__')",action,root,*args],capture_output=True,text=True)
    if not ok:
        assert p.returncode and not p.stdout and '"verified"' not in p.stderr
        return
    assert p.returncode==0,p.stderr
    return p.stdout.strip(),Path(json.loads(p.stderr)['verified'])
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    n=0
    for perm in ('normal','held','held-b','unconfirmed'):
        seed=root/perm
        pin,initial=run("prepare",seed,"--permission",perm)
        previous=None
        for world in ("demo","mid-gap","mid-gap-b","reverse","gap","gap-b","gap-both"):
            folder=shutil.copytree(seed,root/(perm+'-'+world))
            rc,out=run("reveal",folder,pin,"--world",world)
            assert run("read",folder,pin,rc,"--check",out)==(rc,out)
            if previous:
                run("read",folder,pin,rc,"--check",previous,ok=False)
            previous=out
            for ext in ("html","svg"):
                name="before."+ext
                assert (out/name).read_bytes()==(initial/name).read_bytes()
                raw=(out/("after."+ext)).read_text()
                if perm=="unconfirmed":
                    assert "Допуск выхода не подтверждён" in raw and "свободно 101" in raw
                    continue
                for i,(role,next_role) in enumerate([("Енот · выше OI","Лидер оборота"),("Лидер оборота","Полный отказ")]):
                    card=raw.split(role)[1].split(next_role)[0]
                    a=not i
                    cost=60 if a else 70
                    blocked=perm==("held" if a else "held-b")
                    missing=world in ("gap" if a else "gap-b","gap-both")
                    sale=(53 if a else 82) if world=="reverse" else (68 if a else 65)
                    paid=1 if blocked or missing else 2
                    cash=101-cost-paid+(sale if paid==2 else 0)
                    assert f"Свободно {cash} · комиссии {paid}" in card,(perm,world,role,card)
                    assert ("Итог неизвестен" if paid==1 else f"{cash-101:+d} чистыми") in card
                    assert ("Выход запрещён" in card)==blocked
            n+=1
            print(n,perm,world,flush=True)
        run('read',seed,pin,'--permission','held',ok=False)
        run('read',seed,pin,'--world','mid-gap',ok=False)
```

Отправлен только [№228](https://github.com/myenotshop/Crypto/pull/228) по доказательству времени отбора, SHA `fc057df1f8d5709d58b2d134959da4641365a35c`. [№229](https://github.com/myenotshop/Crypto/pull/229) поступил отдельно. Дублей нет, №157 на паузе, остаток подписки не виден. Без слияния и доплат.
