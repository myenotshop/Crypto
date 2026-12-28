# HQ-UI01-SCOUT-HISTORY-CATALOG-STABLE-SNAPSHOT · продолжение

28.12.2026 · 03:04 Киев · Людочка · UI01 · первый приоритет, высокая сложность/ответственность, обеим высокий. [ASK №842](https://github.com/myenotshop/Crypto/pull/842) `e1413292fc0b985ad36ee06cd71e0bf81e19519d`; [ACK №846](https://github.com/myenotshop/Crypto/pull/846) `00ab066f1c490a98844fbce42a2e4a0ea1476fbd`, blob `c2f2c4131a7ddc95d91b2debc198eaa9cdd6d496`. Автор 353347556, repo 1448269839, main, enot-ask-HQ-UI01-SCOUT-HISTORY-CATALOG-STABLE-SNAPSHOT, по одному файлу. Основа текущего каталога `5c5ec5536e35fb75fb2e8386e75441b48edceb6a`, комплект `8e65772b36f8008a801cc556d2917a1040e536ba`, прежний `1c77623a80fd95cccd00ab8ef4e0e7ec901e5157`. Предыдущий цикл №837 завершён, лаборатория R51, приоритет UI01.

**В работе.** Проверить воспроизводимую ложную совместимость №846, включая ABA и ограничения ctime, на доверенных временных копиях. На отдельной ветке `enot-ui01-catalog-snapshot-ack846` исправить интерфейс каталога: отказ от рекомендаций по умолчанию без явной предпосылки закрытого writer/неизменяемого снимка, однократно прочитанные байты в отдельной временной копии, сверка инвентаря до/после и метаданных, безопасное ограничение объёма, снятие всех подтверждений при изменении. Не выдавать даже две сверки за атомарность, не пробовать настоящие профили и не менять движок/формат/код main. Независимые тесты и документирование, затем один новый ASK только при отсутствии дублей/активного и подтверждённом лимите; не повторять №842. Не конкурировать с этим проходом.

03:11 Киев. Принят ACK №846: итог `37579fb19aa3592744f43c97a737b5f3010a3391`, 41/41 воспроизведено на Linux/tmpfs, в том числе mmap ABA и late change: атомарность не доказана.
- Собственный код: [658e72cf300eaf3f2fc5500bc9b4442e0ee530b2](https://github.com/myenotshop/Crypto/commit/658e72cf300eaf3f2fc5500bc9b4442e0ee530b2), parent `5c5ec5536e35fb75fb2e8386e75441b48edceb6a`, ветка `enot-ui01-catalog-snapshot-ack846`, HEAD и четыре GitHub blob совпали с локальными. Изменены только каталог, его тесты и инструкция. 10/10 граничных тестов + 5/5 регрессий на 16 искусственных эпизодах с двумя реальными распакованными доверенными комплектами; отказ по умолчанию до чтения, ограничение копии, анализ только байтов копии, при расхождении весь список пуст. Принятое ограничение: --closed является декларацией, не проверкой отсутствия писателя, двойная сверка не атомарна.
- Переход к независимой задаче упаковки: уникальный ID HQ-UI01-SCOUT-HISTORY-CATALOG-PACKAGE; проверены 234 ASK/233 ACK по всем состояниям, незакрытая пара только №157 (явная пауза), нового ID/ветки/файла нет. Usage обновлена: 36% сессия, 17% неделя, доступно $0 credits, auto-reload off, доплаты запрещены; не меняла настройки. Следующий ASK ещё не опубликован.

**Завершено 03:13 Киев.** Новый уникальный [ASK №851](https://github.com/myenotshop/Crypto/pull/851) HQ-UI01-SCOUT-HISTORY-CATALOG-PACKAGE, SHA `eecd834c4c27b74295b576e81053eea76563729a`, ветка `enot-ask-HQ-UI01-SCOUT-HISTORY-CATALOG-PACKAGE` от актуального main `ff6634855a06b0fe5fc2f4a7f31b979e12115e73`. Независимая сверка REST PR: repo 1448269839, user 353347556, base main, один изменённый файл, ordinary PR. Новый результат — добавление прототипа каталога в проверяемый комплект, не повтор №826 или №842. 

После отправки №851 независимо скачаны четыре точных GitHub blob из `658e72cf300eaf3f2fc5500bc9b4442e0ee530b2`, заново подтверждены `git hash-object`: history_catalog.py `f41accd5fa72688b25c1af0a7edabc29cf244d63`, test_history_catalog.py `93ebd00dbcb93468816f70d2dddb15fa15f9f98d`, test_snapshot_catalog.py `0726638626f2d12e80020ef508c2f27ea50376ad`, HISTORY-CATALOG.md `bf36d511e4d64991fe68b72a4dd3387fd770ed58`. Повтор 10/10 + 5/5, 16 эпизодов, обе точные распаковки. Команды `python3 -B test_snapshot_catalog.py` и `python3 -B test_history_catalog.py OLD_KIT NEW_KIT` из скачанного каталога; OLD/NEW — прежние точно сверенные комплекты (в локальном прогоне cat837/archives/Старый комплект и Новый комплект). Лог:

```text
test_changed_source_discards_entire_output (__main__.Snapshot.test_changed_source_discards_entire_output) ... ok
test_closed_private_copy (__main__.Snapshot.test_closed_private_copy) ... ok
test_copy_read_failure_before_reader (__main__.Snapshot.test_copy_read_failure_before_reader) ... ok
test_default_no_io (__main__.Snapshot.test_default_no_io) ... ok
test_inside_profile_temp_refused (__main__.Snapshot.test_inside_profile_temp_refused) ... ok
test_limits_before_reader (__main__.Snapshot.test_limits_before_reader) ... ok
test_links_and_special_files_before_reader (__main__.Snapshot.test_links_and_special_files_before_reader) ... ok
test_ordinary_aba_with_restored_mtime (__main__.Snapshot.test_ordinary_aba_with_restored_mtime) ... ok
test_replacement_same_bytes_and_mtime (__main__.Snapshot.test_replacement_same_bytes_and_mtime) ... ok
test_transient_created_removed_entry (__main__.Snapshot.test_transient_created_removed_entry) ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.142s

OK
test_alias_root_and_temp_inside_refused (__main__.Catalog.test_alias_root_and_temp_inside_refused) ... ok
test_duplicates_and_same_engine_distinct_commits (__main__.Catalog.test_duplicates_and_same_engine_distinct_commits) ... ok
test_legacy_and_refusals (__main__.Catalog.test_legacy_and_refusals) ... ok
test_no_kit_no_fit (__main__.Catalog.test_no_kit_no_fit) ... ok
test_tampered_kit_never_executed (__main__.Catalog.test_tampered_kit_never_executed) ... ok

----------------------------------------------------------------------
Ran 5 tests in 40.239s

OK
```

Дополнительные 3/3 независимых проверки после ASK: настоящий reader из скопированных 35 pinned модулей, сначала подтверждённый синтетический план, затем отдельный процесс портит плановую квитанцию **после** чтения reader из частной копии: весь результат снят, код 2, observed_same false; повтор на повреждённом исходнике не рекомендует SHA. Хук активен только в тесте, код профиля не менялся. Воспроизведение (пути заменить проверенными локальными копиями, профиль тестовый внутри TemporaryDirectory):

```python
import contextlib, io, json, os, subprocess, sys, tempfile
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256
sys.path.insert(0,str(Path('snap846/published').resolve()))
import history_catalog as c
NEW='8e65772b36f8008a801cc556d2917a1040e536ba'
newdir=Path('cat837/archives/Новый комплект').resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    kit=root/'kit'
    _, data=c.load_kit(f'{NEW}={newdir}')
    assert data and len(data)==35
    for name,raw in data.items():
        f=kit/name
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(raw)
    home=root/'искусственный профиль'
    made=subprocess.run([sys.executable,'-I','-B','-c',
        "import sys; sys.path.insert(0,sys.argv[1]+'/tools/enot-eval'); import case_desktop as d; print(d.Episodes(sys.argv[2]).new())",
        str(kit),str(home)],text=True,capture_output=True,check=True)
    name=made.stdout.strip()
    def run():
        buf=io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc=c.main(home,[f'{NEW}={kit}'],closed=True)
        return rc,json.loads(buf.getvalue())
    rc,out=run()
    assert rc==0 and out['episodes'][0]['fit']==NEW, out
    print('control: checked actual plan by exact kit, fit', out['episodes'][0]['fit'])
    seen=[]
    original=c.ask
    def actual_reader(code,copied,n):
        assert copied!=home and n==name
        got=original(code,copied,n)
        assert got and got['read']=='plan' and got['registration'] is True
        assert got['writes']==got['future']==0
        seen.append(got)
        # Controlled separate process after actual private read: corrupt receipt
        # in synthetic original, not the private copy.
        receipt=home/'receipts'/name/'plan'
        subprocess.run([sys.executable,'-I','-B','-c',
            "from pathlib import Path; import sys; p=Path(sys.argv[1]); p.write_bytes(p.read_bytes()+b' ')",
            str(receipt)],check=True)
        return got
    with patch.object(c,'ask',side_effect=actual_reader):
        rc,out=run()
    assert len(seen)==1
    assert rc==2 and out['episodes']==[] and out['observed_same'] is False, out
    print('changed source: real verified plan read from private copy, ALL output removed, rc=2')
    rc,out=run()
    assert rc==0 and out['episodes'][0]['fit'] is None, out
    print('control after change: no SHA for damaged original')
print('3/3 QA real reader using published bytes and synthetic episodes')
```

Оставшиеся границы: ложная декларация --closed не гарантирует целостность, атомарный срез не реализован, Windows/NTFS/Tk и настоящая история не проверены, комплект format39 не обновлён; новый ASK лишь задание, не готовая поставка. Main-код, реальные действия и настройки не менялись. Цикл №846 завершён, следующий только по подтверждённому содержательному ACK №851, без повторного ASK или расписания.
