# HQ-UI01-SCOUT-HISTORY-UNCOUNTED-ENTRIES · собственная проверка Людочки до обмена

28.12 · UI01 · 1751d7f637f2ca1aed554c9e845876df09365af2 · синтетика Linux. Взяла реальный учебный план из нового комплекта. Исходно одна запись с fit 8e65772b36f8008a801cc556d2917a1040e536ba. Добавила .copy только к имени папки в sessions — осталась одна запись, fit null. После такой же смены имени в receipts код 0, episodes пуст, предупреждения нет. Подставила файл вместо каталога disclosures — тот же результат. Причина в inspect_copy, фильтрация is_dir и EPISODE.fullmatch до учёта аномалий.

Мой вариант — отдельный агрегат полноты рядом с episodes. Незнакомые объекты учитывать раздельно по месту и причине, без сырых имён и без попытки угадывать число сделок. Разрыв структуры корня лишает сводку полноты. Независимый проверенный эпизод сохранить, если это безопасно. Контрпример — одно постороннее имя не должно превращаться в новую попытку или подтверждённый отказ. Сравнить с полным отказом. Запрет на автоматический ремонт и раскрытие результата.

```python
from test_catalog_launch import Launch,SHA
import subprocess,sys,json
Launch.setUpClass()
t=Launch();t.setUp()
try:
    code="""import sys; sys.path.insert(0,sys.argv[1]+'/tools/enot-eval'); import case_desktop as d;print(d.Episodes(sys.argv[2]).new())"""
    uid=subprocess.check_output([sys.executable,'-I','-B','-c',code,t.kit,t.profile],text=True).strip()
    def test():
        r=t.launch(*t.args);o=json.loads(r.stdout)
        print(r.returncode,len(o['episodes']),[e['fit'] for e in o['episodes']],o.keys())
    test()
    for part in ['sessions','receipts']:
        p=t.profile/part/uid
        p.rename(p.with_name(uid+'.copy'))
        test()
    (t.profile/'disclosures').write_text('invalid')
    test()
finally:
    t.doCleanups();Launch.doClassCleanups()

```
