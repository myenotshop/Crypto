"""Compact audit handout. Include computed decisions and attempts, not market archives."""
from pathlib import Path
import json,hashlib,zipfile,sys
ROOT=Path(__file__).resolve().parent
INFO="""Енот · журнал исторической проверки · 30.12.2026
Источник · Binance USD-M M1, декабрь 2025 — май 2026 UTC. В каждом каталоге по файлу на пару.
Срезы и исходы вычислены на истории. Реальных заявок нет.
Сценарии сравниваются на одних всплесках. Не складывать проценты попыток для расчёта доходности счёта.

decisions · все 524 160 решений M5, включая отсутствие сигнала
t · время решения в миллисекундах Unix UTC
status · базовый статус, active и narrow_range считаются всплесками B
label · FIRST первый за открытое окно 6 ч, REPEAT повтор с паузой, CLUSTER соседний, NONE нет сигнала, UNKNOWN неизвестно
reason · основание. up_after_break даёт фильтр H

outcomes · 75 894 исходных всплеска, из них 3 419 отобраны H
known · известна ли история для сравнения
p и h · 1, если соответствующий фильтр оставил попытку, иначе 0
Суффиксы 1 и 2 относятся к задержке входа в минутах.
entry и exit · цена, умноженная на 10 в степени 18. Хранится целым текстом, чтобы не терять точность.
exit_at · время открытия последней минуты удержания. Выход по её закрытию, 60 000 мс позже.
stop · 1 при выходе по закрытию на пороге или ниже
gross · результат до расходов в базисных пунктах. В основной модели вычесть 14 пунктов за полный круг.
adverse · наибольшее снижение от цены входа до минимума минуты удержания в базисных пунктах, положительная величина

По каждой паре значения t возрастают. Пустые исходы нельзя заменять нулями.
Полный ряд минутных свечей восстанавливается из исходных архивов. Реальное время поступления, фандинг, спред и очередь не измерялись.
Контрольные суммы и код в закрытом проекте https://github.com/myenotshop/Crypto/tree/b23e442a5284407d9339ecba2b8c9cf20663b881/tools/history
"""
def build(a,b,target):
    pins=json.loads((ROOT/'pin.json').read_text())['inputs']
    outcomes=json.loads((ROOT/'outcomes.json').read_text())
    def add(z,name,data):
        z.writestr(zipfile.ZipInfo(name,(2026,12,30,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target,'w') as z:
        add(z,'README.txt',INFO.encode('utf-8-sig'))
        for s in sorted(pins):
            for folder,src,expected in [('decisions',a,pins[s]['sha256']),('outcomes',b,outcomes[s])]:
                d=(src/(s+'.csv')).read_bytes()
                if hashlib.sha256(d).hexdigest()!=expected:raise ValueError(s)
                add(z,folder+'/'+s+'.csv',d)
    with zipfile.ZipFile(target) as z:
        if z.testzip() or len(z.namelist())!=21:raise ValueError('archive')
        for prefix,total in [('decisions',524160),('outcomes',75894)]:
            if sum(z.read(n).count(b'\n')-1 for n in z.namelist() if n.startswith(prefix+'/'))!=total:
                raise ValueError(prefix)
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
