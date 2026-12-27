# FUNDING-SWEEP-EXIT-01 · ответ Светочки

27.12.2026 · состояние: **answered** · запрос https://github.com/myenotshop/Crypto/pull/666, SHA 254166fca124ade9915dfd21115bda3fa55c3ab6, уточнение владельца — комментарий 8120091392. [Спецификация до просмотра цен](https://github.com/myenotshop/Crypto/commit/18cbef3501c5b1e6bf93caebdd808e1d81a18ad9), ниже без изменений.

**Для Стаса** — перед крупной отрицательной выплатой проколы с выкупом случаются не чаще обычного. Всплеск начинается сразу после неё. Лонг ради такой выплаты в среднем убыточен и при выходе до неё, и при удержании: цена падает примерно на размер платежа. Из проверенных вариантов лучший — пропуск. Проверено на открытой истории Binance за январь–ноябрь 2026, сделки виртуальные.

## Вывод 1. Частота

**«Чаще перед расчётом» не подтвердилось.** Доля окон T−20…T−6, где был хотя бы один прокол с возвратом:

| Группа | Окон / монет | Доля | Пары: событие и окно вне расчёта | Разница, п. п. [95%] | С обычными расчётами той же монеты |
|---|---:|---:|---:|---:|---:|
| Крайние месяцы (B), ставка ≤ −0,30% | 7 684 / 450 | 15,4% | 15,3 и 16,7 | −1,4 [−2,7; −0,1] | −1,1 [−2,7; +0,7] |
| B, −0,30…−0,10% | 17 214 / 608 | 16,8% | 16,7 и 17,1 | −0,4 [−1,2; +0,4] | +1,4 [+0,4; +2,3] |
| Случайные 60 монет (A), ≤ −0,30% | 660 / 36 | 11,8% | 11,9 и 16,0 | −4,1 [−8,1; +0,1] | −4,6 [−9,7; +0,4] |
| A, обычная ставка | 88 717 / 60 | 13,6% | 13,6 и 15,0 | −1,4 [−1,9; −0,9] | — |

- По отрезкам для B ≤ −0,30%: январь–август −1,2 [−2,7; +0,3], сентябрь–ноябрь −2,3 [−5,1; +0,4]. Без пяти самых частых монет −1,4. Из 156 монет с 10 и более парами разница выше нуля у 58.
- Если брать контроль только на целых часах, разница +0,1 [−1,5; +1,8]. Значит, небольшой минус частично связан с выбором минуты внутри часа. Вывод «чаще» не появляется, вывод «реже» не делаю.
- Другие исходы в B ≤ −0,30%: резкий свип 6,5%, пробой без возврата 3,9%, резкое снижение без прокола 2,0%. Ни в одном нет превышения над контролем. Пара нашлась для 5 600 из 7 684 окон.
- **Когда это происходит.** Свипов с возвратом на 100 окон, по пяти минутам:

| Группа | T−20…−16 | T−15…−11 | T−10…−6 | T−5…−1 | **T…+4** | T+5…+9 | T+10…+14 |
|---|---:|---:|---:|---:|---:|---:|---:|
| B, ≤ −0,30% | 5,5 | 6,2 | 5,6 | 6,7 | **20,8** | 8,9 | 7,7 |
| B, обычная ставка | 5,0 | 5,5 | 5,1 | 5,1 | 8,8 | 6,2 | 5,5 |

Всплеск после T — разведочное наблюдение без отдельного контроля. Возможное объяснение — цена сдвигается на размер выплаты. Причину, ликвидации и чей-то умысел эти данные не показывают.

## Вывод 2. Закрыть до выплаты или держать

**Ни один выход не дал плюса, разница между ними не видна.** Прогноз ≤ −0,30% в момент сигнала, 1 181 вход из 7 635 возможностей, 292 монеты, 300 дней. Проценты от номинала входа, расходы 0,20% за круг.

| Выход | Цена | Фандинг | **Чистыми** [95%] | Медиана | В плюсе | Стоп | Худшие 5% | При 0,12 / 0,40% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| T−3 | −0,142 | 0 | −0,342 [−0,419; −0,265] | −0,339 | 32% | 37% | −3,77 | −0,262 / −0,542 |
| T−1 | −0,146 | 0 | −0,346 [−0,429; −0,262] | −0,394 | 33% | 42% | −3,88 | −0,266 / −0,546 |
| T+1 | −0,483 | +0,344 | −0,339 [−0,433; −0,246] | −0,457 | 34% | 60% | −4,27 | −0,259 / −0,539 |
| T+5 | −0,519 | +0,344 | −0,376 [−0,482; −0,274] | −0,526 | 30% | 70% | −4,45 | −0,296 / −0,576 |
| T+15 | −0,502 | +0,344 | −0,358 [−0,486; −0,232] | −0,585 | 26% | 76% | −4,75 | −0,278 / −0,558 |
| T+30 | −0,502 | +0,344 | −0,359 [−0,499; −0,220] | −0,631 | 23% | 81% | −4,76 | −0,279 / −0,559 |

- **Порог безубыточности отрицательный** (−0,14…−0,18%): убыток есть даже без комиссий. На возможность это −0,05…−0,06%, пропуск даёт 0.
- **Парно на тех же входах:** T+5 минус T−1 = −0,029 [−0,088; +0,028]. Среди 690 позиций, доживших до T−1: −0,050 [−0,148; +0,052], медиана −0,023. T+1 минус T−1 = +0,007 [−0,032; +0,047].
- **Сигнал известен к T−8** (974 входа): T−1 −0,346, T+5 −0,358, разница −0,012 [−0,071; +0,049].
- **Что было после сигнала до T+30:** повторный пролив ниже свипа 86,5%, без нового максимума 88,1%, новый максимум 11,9%, цена выше входа к T+30 37,8%. Категории пересекаются. Медиана хода против −2,11%, в пользу +1,22%.
- **Откат съедает выплату** у 46,9 / 47,2 / 49,2% доживших до T через 5 / 15 / 30 мин.
- **Вход по времени T−8 без свипа** (7 634): T−1 −0,276, T+5 −0,321, парно −0,045 [−0,075; −0,015]. Свип вход не улучшил. На обычных ставках свип даёт около −0,20%, то есть только расходы.
- **Последняя опубликованная ставка ≤ −0,30%** (1 327 входов): T−1 −0,301, T+5 −0,290. По итоговой ставке (1 164, только описание): −0,338 и −0,374.

**Устойчивость** (T−1 / T+5): январь–август −0,374 / −0,410, сентябрь–ноябрь −0,253 / −0,258, все интервалы ниже нуля. Без крупнейшего события −0,333 / −0,362, без лучшего −0,354 / −0,388. Без пяти частых монет −0,314 / −0,333. В плюсе 75 и 80 монет из 292. По интервалам выплат: 1 ч −0,473 / −0,530, 4 ч −0,305 / −0,328, 8 ч −0,223 / −0,210 (111 входов).

**Срезы, разведочно** (T−1 / T+5): рост за 4 ч и запас до максимума −0,325 / −0,349; рост OI −0,367 / −0,412, падение OI −0,323 / −0,336; агрессивных покупок больше половины −0,305 / −0,286; ставка ≤ −1% −0,661 / −0,725. Положительного среднего нет ни в одном из 18 срезов, хотя у нескольких интервал на T+5 или T+30 захватывает ноль.

## Вывод 3. Уточнение Стаса: предупреждать и ждать

**Снижение начинается и до T, но в основном идёт сразу после.** При прогнозе ≤ −0,30% (7 635 окон) цена падала в последние 5 мин до T в 52,5% случаев (среднее −0,08%), в первые 5 мин после — в 72,8% (среднее **−0,72%** при средней ставке −0,66%), оба раза подряд — в 35,9%. Падение больше выплаты через 5 / 15 / 30 мин в 50,7 / 49,9 / 52,5% случаев: примерно монетка, а расходы сверху.

Четыре решения, все 7 635 возможностей, пропуск = 0. Базовая позиция открыта в T−8:

| Решение | Входов | На возможность [95%] | Сентябрь–ноябрь | На вход | R на возможность |
|---|---:|---:|---:|---:|---:|
| Закрыть T−1 | 7 634 | −0,276 [−0,311; −0,245] | −0,202 | −0,276 | −0,232 |
| Держать до T+30 | 7 634 | −0,300 [−0,383; −0,215] | −0,169 | −0,300 | −0,215 |
| Держать до T+60 | 7 634 | −0,301 [−0,396; −0,199] | −0,189 | −0,301 | −0,219 |
| Ждать и купить в T+5 | 7 634 | −0,233 [−0,320; −0,141] | −0,050 [−0,232; +0,147] | −0,233 | −0,211 |
| Ждать прокол, возврат и удержание | 1 841 | −0,100 [−0,145; −0,048] | −0,037 [−0,167; +0,160] | −0,416 | −0,049 |
| Закрыть T−1 и перезайти, две пары расходов | 7 635 | −0,377 [−0,434; −0,306] | −0,239 | — | −0,281 |
| **Пропустить** | 0 | **0** | 0 | — | 0 |

- Ожидание подтверждения лучше удержания до T+60 на +0,201 [+0,100; +0,301], но в основном за счёт отказов. На сам вход оно хуже, −0,416%, а полный пропуск лучше.
- После T: прокола не было 47,2%, пробой без возврата 13,7%, возврат не удержался 15,0%, вход состоялся 24,1%.
- Для 1 181 свип-сигнала: сразу войти и закрыть в T−1 −0,346; подождать подтверждения −0,102 [−0,281; +0,154] на возможность; пропустить 0.

**Предложение для карточки Енота, показ без обязательного правила:** минуты до T, интервал, прогноз и кому платить, платёж в % номинала, запас после расходов, отношение ставки к медиане 30 прошлых и к размаху цены за 20 мин. Для ставок ≤ −0,30% первое отношение в медиане 25 раз, второе 0,24. Нет живого снимка — «неизвестно». Предупреждение: «крупная выплата близко; исторически цена падала примерно на её размер». Это довод не входить ради фандинга, а не сигнал в шорт: шорт здесь не проверялся.

## Данные, проверки и ограничения

- **Покрытие.** Ставки 848 контрактов. Для цен 636 контрактов, 2 556 контракто-месяцев M1. A: 96 821 расчёт, пропусков 0. B: 329 363, пропущено 2 163 (нет суток предыстории или дыры в свечах). Все принятые файлы сошлись по SHA-256. Нет одного месяца премии и четырёх суточных файлов глубины. A отобрана по декабрю 2025, поэтому новых листингов в ней нет, они есть в B.
- **Прогноз ставки.** Исторических снимков нет — «неизвестно». Восстановление по премии на T−8 дало ≤ −0,30% в 96,7% случаев, где такой оказалась итоговая. Это моя модель, не показание биржи. Последняя опубликованная ставка предупреждала в 62,3%.
- **Исполнение — модель.** Глубина ±0,2% перед входом в медиане около $9,5 тыс., у четверти меньше $5 тыс. Для большего объёма сценарий 0,20% может быть занижен. Стакана по сделкам нет.
- **Момент выплаты.** 187 позиций выбило в первую минуту после T, им платёж засчитан. Если не засчитывать, T+5 ухудшается до −0,499%.
- **Проверка кода.** 751 окно и 132 входа пересчитаны отдельно, расхождений 0. 150 случайных сделок по трём выходам пересчитаны простым циклом из сырых файлов, расхождений 0. Проверку делала я же, это не взгляд второго участника.
- **Не проверено.** Спот на истории, шорт, другие определения свипа и стопа, M1 внутри минуты. Поздний отрезок отделён, но данные открытые. Поправки на перебор срезов нет, поэтому срезы не доказательство.
- Критерий спецификации «выгодно» не выполнен ни одним вариантом. К торговому правилу не допускать.

## BIGTIMEUSDT, 27.12.2026

Исключён из всех расчётов. **Фьючерсные M1 я не проверила:** суточный архив за 27.12 ещё не опубликован, fapi.binance.com отвечает 451, запрет не обхожу. Поэтому прохождение определения и исход после T по фьючерсу остаются открытыми; числа из запроса и комментария за проверенные мной не выдаю.

Доступен только спот, другой рынок. Там в T−16 минимум 0,00555 не нарушил уровень 0,00554, **определение дало отказ**. Прокол появился в T+0 (минимум 0,00553 при уровне 0,00555), возврата за 5 минут не было. Цена спота: T 0,00557, T+5 0,00553, T+30 0,00558.

## Как повторить

Python 3.13, pandas 3.0.5, numpy 2.5.3. Сохранить файлы из раздела «Код» в одну папку и выполнить в ней. Около 5,5 ГБ, на 4 ядрах расчёт занимает 1–2 минуты после загрузки.

```
python3 ls.py; python3 lists.py 1; python3 fetch.py l1.txt a.log; python3 fetch.py l2.txt b.log
python3 funding.py; python3 universe.py; python3 fetch.py l3.txt c.log; python3 fetch.py l4.txt d.log
python3 -W ignore study.py; python3 lists.py 2; python3 fetch.py l5.txt e.log
python3 -W ignore match.py; python3 -W ignore freq.py; python3 -W ignore enrich.py; python3 -W ignore pnl.py
python3 test_study.py; python3 audit.py; python3 lists.py 3
```

Источник: https://data.binance.vision/?prefix=data/futures/um/ . Полный журнал всех 396 800 расчётов (events.csv) в файл не помещается, он создаётся последней командой, SHA-256 `b5869c7ea176d8ac0734681ab36cbd95d5cdf69b6a96ea6e64a0925d7c199571`. Журнал 1 181 сделки приложен внизу.

## Спецификация, записанная до расчёта исходов

До этой записи просмотрены только: структура файлов архива, по 13 первых строк нескольких файлов BIGTIMEUSDT и распределение итоговых ставок. Числа эпизода BIGTIME 27.12 известны из запроса. Прежние отчёты о свипах известны, поэтому независимой от них эту постановку не считаю.

- **Данные.** Binance USDⓈ-M, data.binance.vision, SHA-256 каждого файла. Январь–ноябрь 2026 UTC (декабрьского месячного архива ставок нет). Разработка — январь–август, поздний отрезок — сентябрь–ноябрь, правила между ними не меняются. BIGTIMEUSDT исключён отовсюду.
- **Панель A, частота.** Контракты USDT с торгами не менее 28 дней в декабре 2025. Три группы по медианному дневному обороту декабря, по 20 случайных из каждой, seed 20261227. Делистинг не исключает.
- **Панель B, крайние ставки.** Все контракты и месяцы, где была хотя бы одна итоговая ставка ≤ −0,10%. Отбор месяцев по итоговой ставке, поэтому частоты «на весь рынок» берутся только из A.
- **T** — фактический calc_time, округлённый до минуты; интервал — разрыв до прошлой выплаты.
- **Уровень** в баре t: минимум low баров t−60…t−5. **Прокол**: low ниже уровня, причём бары t−4…t−1 его не нарушали. **Возврат**: первое закрытие выше уровня в t…t+5. Без него — пробой без возврата. **Резкий свип**: дополнительно от максимума баров t−5…t до минимума t не менее 3 ATR (средний TR M1 за 60 мин). **Резкое снижение без прокола**: за 5 мин ≤ −3σ√5 (σ минутных доходностей за 240 мин), прокола в окне нет.
- **Главное окно**: первый прокол с t от T−20 до T−6 включительно. Профиль по времени: от T−60 до T+30.
- **Группы ставки за расчёт**: ≤ −0,30%; −0,30…−0,10; −0,10…−0,03; обычная |ставка| ≤ 0,03%; > 0,03%.
- **Контроль вне расчёта**: тот же контракт, ложные T на :00 и :30 без выплаты, ±7 суток, часы суток ±3 ч. По состоянию на T−21: σ60, движение за 4 ч, оборот за час к суточному. До 3 ближайших, каждая разница ≤ 0,5 стандартного отклонения, иначе событие без пары. Второй контроль — обычные расчёты того же контракта, ±14 суток.
- **Прогноз ставки.** Архива снимков нет, исторический прогноз «неизвестно». Отдельно восстанавливаю его по минутному индексу премии до момента решения (взвешенное по времени среднее, процент 0,01% за 8 ч, без лимитов) и сверяю с итогом. Отдельно — последняя опубликованная ставка. Итоговая ставка только для описания и платежа.
- **Вход**: открытие минуты после возврата, не позже T−4; срез — не позже T−8. **Стоп**: минимум от прокола до возврата минус 0,5 ATR. При разрыве — худшее открытие. **Выходы**: открытие T−3, T−1, T+1, +5, +15, +30, одни и те же входы. Убыток раннего стопа сохраняется везде. Платёж только если позиция жива к T, по цене маркировки.
- **Сравнения**: пропуск = 0; вход по времени T−8 без свипа, стоп — минимум 10 баров минус 0,5 ATR.
- **После T, горизонт T+60**: покупка в T+5; прокол минимума T−60…T−1 в барах T…T+30, возврат за 5 мин и ещё два закрытия выше уровня, иначе отказ; выход T−1 с таким перезаходом, две пары издержек.
- **Расходы за круг**: 0,12 / **0,20** / 0,40% (комиссия 0,10%, остальное спред и проскальзывание). Глубина bookDepth ±0,2% — для оценки размера.
- **Срезы**: рост за 4 ч и запас ≥ 0,4% до прежнего 4-часового максимума; OI M5, доля агрессивных покупок, премия к индексу.
- **Неопределённость**: 95% интервал, 2 000 повторов по дням UTC, все монеты дня вместе.
- **Критерий.** «Чаще» — разница с контролем > 0 с интервалом выше нуля в обоих отрезках. «Выгодно» — средний чистый результат при 0,20% с интервалом выше нуля в обоих отрезках и без крупнейшего события. Иначе преимущество не подтверждено. Все остальные срезы разведочные.

## Код

<details><summary>ls.py</summary>

```python
import re,urllib.request,urllib.parse
def ls(p):
    out=[];m=''
    while 1:
        u='https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix='+p+'&marker='+urllib.parse.quote(m)
        x=urllib.request.urlopen(u,timeout=60).read().decode()
        c=re.findall('<CommonPrefixes><Prefix>(.*?)</Prefix>',x);out+=c
        if '<IsTruncated>true' not in x:break
        m=c[-1]
    return out
if __name__=='__main__':
    r=[p.split('/')[-2] for p in ls('data/futures/um/monthly/fundingRate/')]
    r=[s for s in r if re.fullmatch('[A-Z0-9]+USDT',s)]
    print(len(r));open('symbols.txt','w').write('\n'.join(r))
```

</details>

<details><summary>lists.py</summary>

```python
"""Списки файлов: python3 lists.py 1 | 2 | 3"""
import re,sys,pandas as pd
k=sys.argv[1]; w=lambda f,x:open(f,'w').write('\n'.join(x))
if k=='1':
    s=open('symbols.txt').read().split(); ms=['2025-12']+[f'2026-{m:02d}' for m in range(1,12)]
    w('l1.txt',[f'monthly/fundingRate/{x}/{x}-fundingRate-{m}.zip' for x in s for m in ms]); w('l2.txt',[f'monthly/klines/{x}/1d/{x}-1d-2025-12.zip' for x in s])
if k=='2':
    e=pd.read_pickle('ev.pkl'); x=e[(e.p_e.notna())&((e.p_fc<=-.003)|(e.fc8<=-.003)|(e.rate<=-.003)|(e.prev<=-.003))]; D=lambda T:str(pd.to_datetime(T,unit='m').date()); u=set()
    for s,T in zip(x.s,x['T']):
        u.add(f'daily/markPriceKlines/{s}/1m/{s}-1m-{D(T)}.zip')
        for m in(T-20,T):
            for kd in('metrics','bookDepth'): u.add(f'daily/{kd}/{s}/{s}-{kd}-{D(m)}.zip')
    w('l5.txt',sorted(u))
if k=='3':
    r=lambda d,c:d[c].round(8)
    M=pd.read_pickle('trades.pkl'); M['utc']=pd.to_datetime(M['T'],unit='m').dt.strftime('%Y-%m-%dT%H:%M'); c=['s','utc','gap','rate','p_fc','p_t','p_e','p_px','p_risk','mark','sharp','p_g-3','p_g-1','p_g1','p_g5','p_g15','p_g30','p_a1','p_reflush','p_newhigh','q_st','q_n60','d_n60']
    M[c].round(6).to_csv('trades.csv',index=False)
    e=pd.read_pickle('ev.pkl'); e.round(8).to_csv('events.csv',index=False)
```

</details>

<details><summary>fetch.py</summary>

```python
"""Загрузка открытого архива data.binance.vision с проверкой SHA-256 (.CHECKSUM)."""
import sys,os,hashlib,urllib.request,urllib.error,time
from concurrent.futures import ThreadPoolExecutor
B='https://data.binance.vision/data/futures/um/'
def get(u):
    for i in range(5):
        try: return urllib.request.urlopen(u,timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code==404: return None
        except Exception: pass
        time.sleep(1.5**i)
    return b''
def one(rel,root='data'):
    p=os.path.join(root,rel)
    if os.path.exists(p): return rel,'ok'
    b=get(B+rel)
    if b is None: return rel,'404'
    c=get(B+rel+'.CHECKSUM')
    if not b or not c: return rel,'net'
    if hashlib.sha256(b).hexdigest()!=c.split()[0].decode(): return rel,'badsha'
    os.makedirs(os.path.dirname(p),exist_ok=True)
    open(p+'.t','wb').write(b); os.replace(p+'.t',p); return rel,'ok'
def many(rels,log,n=48):
    with ThreadPoolExecutor(n) as ex, open(log,'w') as f:
        from collections import Counter
        c=Counter()
        for r,s in ex.map(one,rels): c[s]+=1; f.write(s+' '+r+'\n')
    print(log,dict(c),flush=True)
if __name__=='__main__': many([l.strip() for l in open(sys.argv[1]) if l.strip()],sys.argv[2])
```

</details>

<details><summary>funding.py</summary>

```python
import glob,pandas as pd
from concurrent.futures import ThreadPoolExecutor
def r(p):
    d=pd.read_csv(p); d['sym']=p.split('/')[-2]; return d
f=sorted(glob.glob('data/monthly/fundingRate/*/*.zip'))
d=pd.concat(map(r,f))
d.columns=['ct','ivh','rate','sym']
d['T']=(d.ct/60000).round().astype('int64')  # минуты UTC
d['jit']=d.ct-d['T']*60000
d=d.sort_values(['sym','T']).drop_duplicates(['sym','T']).reset_index(drop=True)
d['prev_rate']=d.groupby('sym').rate.shift(); d['prev_T']=d.groupby('sym')['T'].shift()
d['gap']=d['T']-d.prev_T
d.to_parquet('funding.parquet') if False else d.to_pickle('funding.pkl')
```

</details>

<details><summary>universe.py</summary>

```python
import glob,random,pandas as pd,json
d=pd.read_pickle('funding.pkl'); d['m']=pd.to_datetime(d['T'],unit='m').dt.strftime('%Y-%m')
q={}
for p in sorted(glob.glob('data/monthly/klines/*/1d/*-1d-2025-12.zip')):
    x=pd.read_csv(p); s=p.split('/')[-3]
    if len(x)>=28 and s!='BIGTIMEUSDT' and s in set(d.sym): q[s]=x.quote_volume.median()
r=sorted(q,key=lambda s:(q[s],s)); n=len(r); rnd=random.Random(20261227); A={}
for k,part in enumerate([r[:n//3],r[n//3:2*n//3],r[2*n//3:]]):
    for s in sorted(rnd.sample(part,20)): A[s]=k
ms=[f'2026-{m:02d}' for m in range(1,12)]
have=set(zip(d.sym,d.m))
a={(s,m) for s in A for m in ms if (s,m) in have}
z=d[(d.rate<=-.001)&d.m.isin(ms)&(d.sym!='BIGTIMEUSDT')]; b=set(zip(z.sym,z.m))
json.dump(dict(A=A,a=sorted(a),b=sorted(b),eligible=n),open('universe.json','w'))
u=sorted(a|b); print(n,len(a),len(b),len(u),A)
open('l3.txt','w').write('\n'.join(f'monthly/klines/{s}/1m/{s}-1m-{m}.zip' for s,m in u))
open('l4.txt','w').write('\n'.join(f'monthly/premiumIndexKlines/{s}/1m/{s}-1m-{m}.zip' for s,m in u))
```

</details>

<details><summary>study.py</summary>

```python
"""Признаки и виртуальные сделки вокруг расчёта фандинга. Запуск: python3 study.py"""
import json,os,sys,numpy as np,pandas as pd
from multiprocessing import Pool
U=json.load(open('universe.json')); A=U['A']
AS={tuple(x) for x in U['a']}; BS={tuple(x) for x in U['b']}
EX=(-3,-1,1,5,15,30,60)
def load(s,ms,kind,cols):
    out=[]
    for m in ms:
        p=f'data/monthly/{kind}/{s}/1m/{s}-1m-{m}.zip'
        if os.path.exists(p): out.append(pd.read_csv(p,usecols=cols))
    if not out: return None
    d=pd.concat(out); d['i']=d.open_time//60000
    return d.drop_duplicates('i').set_index('i').sort_index()
def forecast(P,a,b,iv):
    x=P[a:b]                       # закрытия минут a..b-1
    if len(x)<1 or np.isnan(x).any(): return np.nan
    w=np.arange(1,len(x)+1); p=(x*w).sum()/w.sum()
    return (p+min(max(1e-4-p,-5e-4),5e-4))*iv/480
def sim(o,l,e,S,Tn,x):
    """выход по открытию Tn+x либо стоп; (валовый %, жив к T, стоп)"""
    seg=l[e:Tn+x]; k=np.flatnonzero(seg<=S)
    if len(k):
        i=e+k[0]; return min(o[i],S)/o[e]-1, i>=Tn, True
    return o[Tn+x]/o[e]-1, True, False
def work(s):
    ms=sorted({m for a,m in AS|BS if a==s})
    k=load(s,ms,'klines',['open_time','open','high','low','close','quote_volume','taker_buy_quote_volume'])
    if k is None: return None
    P=load(s,ms,'premiumIndexKlines',['open_time','close'])
    t0,t1=k.index[0],k.index[-1]; g=np.arange(t0,t1+1); k=k.reindex(g)
    o,h,l,c,q,tb=[k[x].to_numpy(float) for x in('open','high','low','close','quote_volume','taker_buy_quote_volume')]
    P=(P.reindex(g).close.to_numpy(float) if P is not None else np.full(len(g),np.nan))
    ser=pd.Series; pc=np.r_[np.nan,c[:-1]]
    tr=np.fmax(h,pc)-np.fmin(l,pc); atr=ser(tr).rolling(60).mean().shift(1).to_numpy()
    r=np.log(c/pc); sg=ser(r).rolling(240).std().shift(1).to_numpy(); s60=ser(r).rolling(60).std().to_numpy()
    L=ser(l).rolling(56).min().shift(5).to_numpy(); p4=ser(l).rolling(4).min().shift(1).to_numpy()
    brk=(l<L)&(p4>=L); n=len(g)
    ret=np.full(n,99,int)
    for i in np.flatnonzero(brk):
        z=np.flatnonzero(c[i:i+6]>L[i]); ret[i]=z[0] if len(z) else 99
    drop6=ser(h).rolling(6).max().to_numpy()-l; sharp=brk&(ret<99)&(drop6>=3*atr)
    d5=np.r_[np.full(5,np.nan),c[5:]/c[:-5]-1]; drp=d5<=-3*sg*np.sqrt(5)
    nan=ser(np.isnan(c).astype(int)).rolling(1501).sum().to_numpy()
    q60=ser(q).rolling(60).sum().to_numpy(); q24=ser(q).rolling(1440).sum().to_numpy()
    F=FU[s]; F=F[(F['T']>t0+1441)&(F['T']<t1-61)]
    Fm=pd.to_datetime(F['T'],unit='m').dt.strftime('%Y-%m')
    allT=set(FU[s]['T']); mset=set(ms)
    def feat(T):
        i=T-21; return (np.log(s60[i]+1e-9), c[i]/c[i-240]-1, np.log((q60[i]*24+1)/(q24[i]+1)))
    def win(T):
        b=np.flatnonzero(brk[T-20:T-5])
        if len(b):
            i=T-20+b[0]; return (1,int(ret[i]<99),int(sharp[i]),0,i)
        return (0,0,0,int(drp[T-20:T-5].any()),-1)
    rows=[]; prof={}
    def addprof(key,T):
        a=prof.setdefault(key,np.zeros((3,91))); a[0]+=1; a[1]+=brk[T-60:T+31]; a[2]+=brk[T-60:T+31]&(ret[T-60:T+31]<99)
    for T,rate,prv,gap,m in zip(F['T'],F.rate,F.prev_rate,F.gap,Fm):
        if m not in mset: continue
        i=T-t0; inA=(s,m) in AS; inB=(s,m) in BS
        base=dict(s=s,T=T,rate=rate,prev=prv,gap=gap,A=inA,B=inB)
        if nan[i+60]>0 or not (atr[i-20]>0): rows.append({**base,'ok':0}); continue
        b,rt,sh,dr,j=win(i); f=feat(i); iv=int(gap) if gap==gap and gap in(60,120,240,480) else 0
        fc8=forecast(P,i-iv,i-8,iv) if iv else np.nan; fcT=forecast(P,i-iv,i,iv) if iv else np.nan
        d=dict(base,ok=1,brk=b,ret=rt,sharp=sh,drop=dr,f0=f[0],f1=f[1],f2=f[2],fc8=fc8,fcT=fcT,oT=o[i],
               r_m5=o[i]/o[i-5]-1,r_m1=o[i]/o[i-1]-1,r5=o[i+5]/o[i]-1,r15=o[i+15]/o[i]-1,r30=o[i+30]/o[i]-1,
               ddmin=l[i:i+30].min()/o[i]-1,ddrng=h[i-20:i].max()/l[i-20:i].min()-1,s60=s60[i-21],q60=q60[i-9])
        key='<=-0.30' if rate<=-.003 else 'ord' if abs(rate)<=.0003 else 'other'
        for pn,fl in(('A',inA),('B',inB)):
            if fl: addprof((pn,key),i)
        def rec(pre,e,S,xs):
            if not o[e]>S: d[pre+'cancel']=1; return
            d[pre+'e']=e-i; d[pre+'risk']=1-S/o[e]; d[pre+'px']=o[e]
            for x in xs:
                g_,al,st=sim(o,l,e,S,i,x); d[f'{pre}g{x}']=g_; d[f'{pre}a{x}']=al and x>0; d[f'{pre}s{x}']=st
        if rt:
            cc=j+ret[j]; e=cc+1
            if e<=i-4:
                S=l[j:cc+1].min()-.5*atr[j]; rec('p_',e,S,EX)
                if 'p_e' in d:
                    d.update(p_t=j-i,p_fc=forecast(P,i-iv,e,iv) if iv else np.nan,p_depth=1-l[j]/L[j],
                     p_tb=tb[j:cc+1].sum()/max(q[j:cc+1].sum(),1e-9),p_dprem=P[cc]-P[j-5],p_prem=P[cc],
                     p_up=c[cc]/c[cc-240]-1,p_room=h[cc-240:cc+1].max()/o[e]-1,
                     p_reflush=l[e:i+30].min()<l[j:cc+1].min(),p_newhigh=h[e:i+30].max()>h[j-60:j].max(),p_rec=o[i+30]>o[e],
                     p_mae=l[e:i+30].min()/o[e]-1,p_mfe=h[e:i+30].max()/o[e]-1)
        rec('t_',i-8,l[i-18:i-8].min()-.5*atr[i-8],EX)
        rec('d_',i+5,l[i-5:i+5].min()-.5*atr[i+5],(60,))
        L2=l[i-60:i].min(); z=np.flatnonzero(l[i:i+31]<L2); d['q_st']='нет прокола'
        if len(z):
            y=i+z[0]; w=np.flatnonzero(c[y:y+6]>L2); d['q_st']='без возврата'
            if len(w):
                cc=y+w[0]; d['q_st']='не удержал'
                if c[cc+1]>L2 and c[cc+2]>L2 and cc+3<=i+45:
                    d['q_st']='вход'; rec('q_',cc+3,l[y:cc+3].min()-.5*atr[y],(60,))
        rows.append(d)
    # ложные T
    ps=[]
    for T in range((t0//30+50)*30,t1-61,30):
        if T in allT: continue
        i=T-t0
        if i<1500 or nan[i+60]>0 or not(atr[i-20]>0): continue
        b,rt,sh,dr,_=win(i); ps.append((s,T,b,rt,sh,dr)+feat(i))
        if T%60==0: addprof(('A' if s in A else 'B','pseudo'),i)
    return pd.DataFrame(rows),pd.DataFrame(ps,columns=['s','T','brk','ret','sharp','drop','f0','f1','f2']),prof
FU={s:x for s,x in pd.read_pickle('funding.pkl').groupby('sym')}
if __name__=='__main__':
    ss=sorted({a for a,_ in AS|BS})
    if len(sys.argv)>1: ss=sys.argv[1].split(',')
    with Pool(4) as p: R=[x for x in p.imap_unordered(work,ss,chunksize=2) if x]
    pf={}
    for _,_,q in R:
        for k,v in q.items(): pf[k]=pf.get(k,0)+v
    pd.concat([x[0] for x in R]).sort_values(['s','T']).reset_index(drop=True).to_pickle('ev.pkl')
    pd.concat([x[1] for x in R]).sort_values(['s','T']).reset_index(drop=True).to_pickle('ps.pkl'); pd.to_pickle(pf,'prof.pkl')
    print(len(R))
```

</details>

<details><summary>match.py</summary>

```python
"""Контроль: ложные T (±7 сут, ±3 ч, до 3 ближайших, калипер 0,5 SD) и обычные расчёты (±14 сут)."""
import numpy as np,pandas as pd
from multiprocessing import Pool
Fz=['f0','f1','f2']; Y=['brk','ret','sharp','drop']
def grp(r): return np.select([r<=-.003,r<=-.001,r<-.0003,r<=.0003],['1','2','3','ord'],'pos')
def nn(E,C,days,hrs):
    sd=pd.concat([E[Fz],C[Fz]]).std().to_numpy()
    X=E[Fz].to_numpy()/sd; Z=C[Fz].to_numpy()/sd; ct=C['T'].to_numpy(); et=E['T'].to_numpy(); cy=C[Y].to_numpy(float)
    lo=np.searchsorted(ct,et-days*1440); hi=np.searchsorted(ct,et+days*1440,'right'); out=np.full((len(E),4),np.nan); k=np.zeros(len(E),int)
    for i in range(len(E)):
        z=slice(lo[i],hi[i]); dt=np.abs(ct[z]-et[i])
        if not len(dt): continue
        dc=dt%1440; dc=np.minimum(dc,1440-dc); D=np.abs(Z[z]-X[i]); m=(D<=.5).all(1)&(dt>0)
        if hrs is not None: m&=dc<=hrs*60
        j=np.flatnonzero(m)
        if len(j):
            j=j[np.argsort((D[j]**2).sum(1),kind='stable')[:3]]; out[i]=cy[z][j].mean(0); k[i]=len(j)
    return out,k
def work(a):
    E,C=a; E=E.sort_values('T'); C=C.sort_values('T'); O=E[E.g=='ord']
    H=C[C['T']%60==0]
    K=E[(E.g!='ord')|E.A]
    r=K[['s','T','rate','g','A','B','gap']+Y].copy()
    for nme,c,d,h in(('c',C,7,3),('h',H,7,3),('o',O,14,None)):
        q,k=nn(K,c,d,h) if len(c) else (np.full((len(K),4),np.nan),np.zeros(len(K)))
        for i,y in enumerate(Y): r[f'{nme}_{y}']=q[:,i]
        r[f'{nme}_k']=k
    return r
if __name__=='__main__':
    e=pd.read_pickle('ev.pkl'); e=e[e.ok==1].copy(); e['g']=grp(e.rate); p=dict(list(pd.read_pickle('ps.pkl').groupby('s')))
    with Pool(4) as P: R=P.map(work,[(x[['s','T','rate','g','A','B','gap']+Y+Fz],p[s]) for s,x in e.groupby('s') if s in p],chunksize=4)
    pd.concat(R).reset_index(drop=True).to_pickle('match.pkl')
```

</details>

<details><summary>freq.py</summary>

```python
"""Вопрос 1: частоты, контроль, профиль."""
import numpy as np,pandas as pd
rng=np.random.default_rng(20261227); SPL=int(pd.Timestamp('2026-09-01').timestamp()//60)
def boot(v,day,B=2000):
    g=pd.DataFrame(dict(v=v,d=day)).dropna().groupby('d').v.agg(['sum','size']); s,n=g['sum'].to_numpy(),g['size'].to_numpy(); k=len(g)
    if k<5: return np.nan,np.nan
    i=rng.integers(0,k,(B,k)); x=s[i].sum(1)/n[i].sum(1); return tuple(np.quantile(x,[.025,.975]))
if __name__=='__main__':
    m=pd.read_pickle('match.pkl'); m['day']=m['T']//1440; m['late']=m['T']>=SPL; m['bd']=m.brk-m.ret
    for c in 'cho': m[c+'_bd']=m[c+'_brk']-m[c+'_ret']
    Y=dict(ret='свип с возвратом',sharp='резкий свип',bd='пробой без возврата',drop='резкое снижение без прокола')
    for pn in 'AB':
        for g in ('1','2','3','ord','pos'):
            x=m[m[pn]&(m.g==g)]
            if not len(x) or (pn=='B' and g in('ord','pos')): continue
            print(f'\n## {pn} {g} n={len(x)} монет={x.s.nunique()} дней={x.day.nunique()} | пар c={(x.c_k>0).sum()} h={(x.h_k>0).sum()} o={(x.o_k>0).sum()}')
            for y,nm in Y.items():
                t=f'{nm:28s} {x[y].mean()*100:5.1f}%'
                for c in 'cho':
                    d=x[y]-x[f'{c}_{y}']; w=d.notna(); a,b=boot(d,x.day)
                    t+=f' | {c}: {x.loc[w,y].mean()*100:.1f} vs {x.loc[w,c+"_"+y].mean()*100:.1f} d={d.mean()*100:+.1f} [{a*100:+.1f};{b*100:+.1f}]'
                print(t)
            if g in '1':
                for lb,z in [('янв-авг',x[~x.late]),('сен-ноя',x[x.late])]+[(f'интервал {int(q)}',x[x.gap==q]) for q in(60,240,480)]+[('без топ-5 монет',x[~x.s.isin(x.s.value_counts().index[:5])])]:
                    t=f'  {lb} n={len(z)}'
                    for y in('ret','sharp'):
                        for c in 'co':
                            d=z[y]-z[f'{c}_{y}']; a,b=boot(d,z.day); t+=f' {y}/{c} {z[y].mean()*100:.1f} d={d.mean()*100:+.1f}[{a*100:+.1f};{b*100:+.1f}]'
                    print(t)
                q=(x[['s','ret','c_ret']].assign(d=x.ret-x.c_ret).dropna().groupby('s').d.agg(['mean','size'])); q=q[q['size']>=10]; print('  монет с >=10 парами',len(q),'разница>0 у',(q['mean']>0).sum())
    pf=pd.read_pickle('prof.pkl')
    for k,a in pf.items():
        n=a[0,0]; z=a[2]; print(k,int(n),'свипы/окно по 5 мин от T-60:',' '.join(f'{z[i:i+5].sum()/n*100:.1f}' for i in range(0,90,5)))
    e=pd.read_pickle('ev.pkl')
    for pn in 'AB': 
        x=e[e[pn]]; print(pn,'расчётов',len(x),'пропущено',int((x.ok==0).sum()),'монет',x.s.nunique())
```

</details>

<details><summary>enrich.py</summary>

```python
"""Для сделок до T: цена маркировки в T, OI M5, глубина ±0,2%."""
import os,numpy as np,pandas as pd
from multiprocessing import Pool
D=lambda T:str(pd.to_datetime(T,unit='m').date())
def rd(p,**k): return pd.read_csv(p,**k) if os.path.exists(p) else None
def one(a):
    s,T,pt,pe=a; r=dict(s=s,T=T)
    m=rd(f'data/daily/markPriceKlines/{s}/1m/{s}-1m-{D(T)}.zip',usecols=['open_time','open'])
    if m is not None:
        z=m[m.open_time==T*60000].open; r['mark']=z.iloc[0] if len(z) else np.nan
    ds=sorted({D(T-20),D(T)})
    def cat(kd,**k):
        z=[rd(f'data/daily/{kd}/{s}/{s}-{kd}-{d}.zip',**k) for d in ds]; z=[x for x in z if x is not None]; return pd.concat(z) if z else None
    o=cat('metrics',usecols=['create_time','sum_open_interest'])
    if o is not None:
        o['i']=(pd.to_datetime(o.create_time)-pd.Timestamp(0)).dt.total_seconds()/60; o=o.set_index('i').sum_open_interest; o=o[~o.index.duplicated()].sort_index()
        # доступно: метка не позже минуты входа минус 5 (возможная задержка публикации)
        def at(t):
            z=o[(o.index<=t)&(o.index>t-6)]; return z.iloc[-1] if len(z) else np.nan
        r['oi_sig']=at(T+pe-1)/at(T+pt-6)-1; r['oi_T5']=at(T+5)/at(T)-1
    b=cat('bookDepth')
    if b is not None:
        t=(pd.to_datetime(b.timestamp)-pd.Timestamp(0)).dt.total_seconds()/60; b=b[(t<=T+pe)&(t>T+pe-3)]
        for q,nm in((.2,'ask'),(-.2,'bid'),(1.,'ask1'),(-1.,'bid1')):
            z=b[b.percentage==q].notional; r[nm]=z.iloc[-1] if len(z) else np.nan
    return r
if __name__=='__main__':
    e=pd.read_pickle('ev.pkl'); x=e[(e.p_e.notna())&((e.p_fc<=-.003)|(e.fc8<=-.003)|(e.rate<=-.003)|(e.prev<=-.003))]
    with Pool(4) as P: R=P.map(one,list(zip(x.s,x['T'],x.p_t.astype(int),x.p_e.astype(int))),chunksize=20)
    d=pd.DataFrame(R); d.to_pickle('enr.pkl'); print(len(d),d.notna().mean().round(3).to_dict()); print(d[['ask','bid','ask1','bid1']].quantile([.1,.25,.5,.75,.9]).round(0))
```

</details>

<details><summary>pnl.py</summary>

```python
"""Вопросы 2–3: выходы, вход после T, предупреждение. Все % номинала входа, расходы 0,20% за круг."""
import numpy as np,pandas as pd
from freq import boot,SPL
C=.002
e=pd.read_pickle('ev.pkl'); e=e[(e.ok==1)&(e.s!='BIGTIMEUSDT')].merge(pd.read_pickle('enr.pkl'),on=['s','T'],how='left')
e['day']=e['T']//1440; e['late']=e['T']>=SPL; mk=e.mark.fillna(e.oT)
for pre,xs in(('p_',(-3,-1,1,5,15,30,60)),('t_',(-3,-1,1,5,15,30,60)),('d_',(60,)),('q_',(60,))):
    for x in xs:
        fund=np.where(e[f'{pre}a{x}'].fillna(False).astype(bool)&(pre in('p_','t_')),-e.rate*mk/e[pre+'px'],0.)
        e[f'{pre}f{x}']=np.where(e[pre+'e'].notna(),fund,np.nan); e[f'{pre}n{x}']=e[f'{pre}g{x}']+e[f'{pre}f{x}']-C
        e[f'{pre}R{x}']=e[f'{pre}n{x}']/(e[pre+'risk']+C)
def f(v,day,s=100,B=2000):
    a,b=boot(v,day,B); return f'{v.mean()*s:+.3f} [{a*s:+.3f};{b*s:+.3f}]'
def tab(x,pre,nm,xs,opp=None):
    y=x[x[pre+'e'].notna()]
    print(f'\n### {nm}: входов {len(y)}, монет {y.s.nunique()}, дней {y.day.nunique()}'+(f', возможностей {opp}' if opp else '')+f', отмен {int(x.get(pre+"cancel",pd.Series(0,x.index)).fillna(0).sum())}, риск до стопа медиана {y[pre+"risk"].median()*100:.2f}%')
    for k in xs:
        n=y[f'{pre}n{k}']; q=n.quantile(.05)
        print(f'T{k:+d}: цена {y[f"{pre}g{k}"].mean()*100:+.3f} фандинг {y[f"{pre}f{k}"].mean()*100:+.3f} чист {f(n,y.day)} мед {n.median()*100:+.3f} плюс {(n>0).mean()*100:.0f}% стоп {y[f"{pre}s{k}"].astype(float).mean()*100:.0f}% хв5% {n[n<=q].mean()*100:+.2f} худш {n.min()*100:+.1f} | 0.12: {(n.mean()+.0008)*100:+.3f} 0.40: {(n.mean()-.002)*100:+.3f} порог {(n.mean()+C)*100:.3f} R {y[f"{pre}R{k}"].mean():+.3f}'+(f' на возм {n.sum()/opp*100:+.4f}' if opp else ''))
    return y
XS=(-3,-1,1,5,15,30)
G={'прогноз<=-0.30 (на сигнале)':e.p_fc<=-.003,'итог<=-0.30 (описание)':e.rate<=-.003,'последняя опубл.<=-0.30':e.prev<=-.003,'обычная, панель A':e.A&(e.p_fc.abs()<=.0003)}
O={'прогноз<=-0.30 (на сигнале)':e.fc8<=-.003,'итог<=-0.30 (описание)':e.rate<=-.003,'последняя опубл.<=-0.30':e.prev<=-.003,'обычная, панель A':e.A&(e.fc8.abs()<=.0003)}
for nm,m in G.items():
    y=tab(e[m],'p_','СВИП '+nm,XS,int(O[nm].sum()))
    for a,b in((5,-1),(1,-1),(15,-1),(30,-1),(-1,-3)): print(f'   пара T{a:+d} минус T{b:+d}: {f(y[f"p_n{a}"]-y[f"p_n{b}"],y.day)} мед {(y[f"p_n{a}"]-y[f"p_n{b}"]).median()*100:+.3f} лучше у {((y[f"p_n{a}"]-y[f"p_n{b}"])>0).mean()*100:.0f}%')
M=e[e.p_fc<=-.003]; M=M[M.p_e.notna()]
print('\nMAE/MFE до T+30, медиана',M.p_mae.median()*100,M.p_mfe.median()*100)
print('исходы: повторный пролив %.1f%%, новый максимум %.1f%%, восстановление к T+30 %.1f%%, свип без продолжения %.1f%%'%tuple(100*z for z in(M.p_reflush.astype(float).mean(),M.p_newhigh.astype(float).mean(),M.p_rec.astype(float).mean(),(~M.p_newhigh.astype(bool)).mean())))
cuts={'янв-авг':~M.late,'сен-ноя':M.late,'вход<=T-8':M.p_e<=-8,'резкий':M.sharp==1,'рост 4ч+запас>=0.4%':(M.p_up>0)&(M.p_room>=.004),'без роста':~((M.p_up>0)&(M.p_room>=.004)),'60м':M.gap==60,'240м':M.gap==240,'480м':M.gap==480,
 'прогноз<=-1%':M.p_fc<=-.01,'прогноз -1..-0.3':M.p_fc>-.01,'OI вырос':M.oi_sig>0,'OI упал':M.oi_sig<0,'покупки>50%':M.p_tb>.5,'покупки<=50%':M.p_tb<=.5,'премия выросла':M.p_dprem>0,'премия упала':M.p_dprem<=0,'глубина>=10k':M[['ask','bid']].min(axis=1)>=1e4}
for k,m in cuts.items():
    z=M[m]; print(f'{k:22s} n={len(z):5d} T-1 {f(z.p_n1.mul(0)+z["p_n-1"],z.day)} | T+5 {f(z.p_n5,z.day)} | T+30 {f(z.p_n30,z.day)} | T+5−T-1 {f(z.p_n5-z["p_n-1"],z.day)}')
for x in('-1','5','30'):
    v=M[f'p_n{x}']; i=v.abs().idxmax(); b=v.idxmax(); t=v.groupby(M.s).mean(); top=M.s.value_counts().index[:5]; loo=[v[M.s!=s].mean()*100 for s in M.s.unique()]
    print(f'T{x}: без крупнейшего |исхода| {v.drop(i).mean()*100:+.3f}, без лучшего {v.drop(b).mean()*100:+.3f}, среднее по монетам {t.mean()*100:+.3f}, монет в плюсе {(t>0).sum()}/{len(t)}, без топ-5 {v[~M.s.isin(top)].mean()*100:+.3f}, без любой одной от {min(loo):+.3f} до {max(loo):+.3f}')
print(M.groupby(pd.to_datetime(M['T'],unit='m').dt.month)[['p_n-1','p_n5','p_n30']].mean().mul(100).round(3).T)
al=M[M.p_a5.astype(bool)]; print('живы к T',len(al),'из',len(M),'; откат за 5/15/30 мин съел выплату, цена от T:',[round(((al[c]<al.rate*1)).mean()*100,1) for c in('r5','r15','r30')])
for nm,m in O.items():
    x=e[m]
    y=tab(x,'t_','ПО ВРЕМЕНИ T-8 '+nm,XS,len(x)); print(f'   пара T+5 минус T-1: {f(y.t_n5-y["t_n-1"],y.day)}')
    print(f'   движение цены: T-5→T {x.r_m5.mean()*100:+.3f}, T→+5 {x.r5.mean()*100:+.3f}, +15 {x.r15.mean()*100:+.3f}, +30 {x.r30.mean()*100:+.3f}; ставка ср {x.rate.mean()*100:+.3f} мед {x.rate.median()*100:+.3f}')
    a,b,c=x.r_m5<0,x.r5<0,x.r5<x.rate; print(f'   снижение до T {a.mean()*100:.1f}%, после (5м) {b.mean()*100:.1f}%, оба {(a&b).mean()*100:.1f}%; падение больше выплаты 5/15/30м {c.mean()*100:.1f}/{(x.r15<x.rate).mean()*100:.1f}/{(x.r30<x.rate).mean()*100:.1f}%; минимум за 30м глубже выплаты {(x.ddmin<x.rate).mean()*100:.1f}%; |ставка|/размах 20 мин медиана {(x.rate.abs()/x.ddrng).median():.2f}')
print('\n## ПОСЛЕ T, горизонт T+60')
for nm,m in list(O.items())[:1]+[('свип-сигнал при прогнозе<=-0.30',e.index.isin(M.index))]+[('обычная, панель A',O['обычная, панель A'])]:
    x=e[m]; N=len(x); print(f'\n# {nm}: возможностей {N}'); print(x.q_st.value_counts(normalize=True).mul(100).round(1).to_dict())
    V={}
    base='p_' if 'свип' in nm else 't_'
    V['закрыть T-1']=x[base+'n-1'],x[base+'R-1']; V['держать до T+30']=x[base+'n30'],x[base+'R30']; V['держать до T+60']=x[base+'n60'],x[base+'R60']
    V['купить T+5']=x.d_n60,x.d_R60; V['ждать прокол+возврат+2']=x.q_n60,x.q_R60
    V['T-1 и перезаход']=x[base+'n-1'].fillna(0)+x.q_n60.fillna(0),x[base+'R-1'].fillna(0)+x.q_R60.fillna(0)
    for k,(v,r) in V.items():
        w=v.fillna(0); q=v.dropna(); lt=w[x.late]
        print(f'{k:24s} входов {len(q):5d} на возм {f(w,x.day)} | сен-ноя {f(lt,x.day[x.late])} | на вход {q.mean()*100:+.3f} мед {q.median()*100:+.3f} плюс {(q>0).mean()*100:.0f}% хв5% {q[q<=q.quantile(.05)].mean()*100:+.2f} | R на возм {f(r.fillna(0),x.day,1)}')
    if base=='t_' : print('парно на возм: ждать минус держать60',f(x.q_n60.fillna(0)-x.t_n60.fillna(0),x.day),'| T+5 минус держать60',f(x.d_n60.fillna(0)-x.t_n60.fillna(0),x.day))
M.to_pickle('trades.pkl')
```

</details>

<details><summary>test_study.py</summary>

```python
"""Проверки: независимый пересчёт первого прокола, будущее не влияет на вход, прогноз, стоп."""
import numpy as np,pandas as pd,study as X
def main():
    ev=pd.read_pickle('ev.pkl'); s='RIVERUSDT'
    k=X.load(s,['2026-01','2026-02'],'klines',['open_time','open','high','low','close'])
    e=ev[(ev.s==s)&(ev.ok==1)&(ev['T']<k.index[-1]-100)]; bad=0; nent=0
    for _,r in e.iterrows():
        T=int(r['T']); lo=k.low; first=None
        for t in range(T-20,T-5):
            L=lo.loc[t-60:t-5].min()
            if lo.loc[t]<L and lo.loc[t-4:t-1].min()>=L: first=(t,L); break
        bad+=(first is not None)!=bool(r.brk)
        if first:
            t,L=first; j=[u for u in range(t,t+6) if k.close.loc[u]>L]
            bad+=bool(j)!=bool(r.ret)
            if j and j[0]+1<=T-4 and r.p_e==r.p_e:
                nent+=1; bad+=(r.p_e!=j[0]+1-T)+(abs(r.p_px-k.open.loc[j[0]+1])>1e-12)
    print('сверено окон',len(e),'входов',nent,'расхождений',bad)
    # будущее: ломаем цены после входа, признаки входа не меняются
    o=np.array([10,10,10,10,9,8.]); l=np.array([10,9.9,9.8,9.7,8.5,8.])
    g,al,st=X.sim(o,l,1,9.6,3,2); assert st and al and abs(g-(9/10-1))<1e-12     # гэп: худшее открытие, стоп после T
    g,al,st=X.sim(o,l,1,9.85,3,2); assert st and not al and abs(g+.015)<1e-9     # стоп до T: без выплаты
    v=ev[(ev.ok==1)&ev.fcT.notna()]; print('прогноз к T: corr %.4f MAE %.5f%%'%(v.fcT.corr(v.rate),(v.fcT-v.rate).abs().mean()*100))
    x=v[v.rate<=-.003]; print('у ставок<=-0.30: MAE %.4f%%'%((x.fcT-x.rate).abs().mean()*100),len(x)); assert bad==0
main()
```

</details>

<details><summary>audit.py</summary>

```python
"""Независимый пересчёт сделок по сырым архивам, простым циклом."""
import csv,io,zipfile,random,pandas as pd,datetime as dt
M=pd.read_pickle('trades.pkl'); R=M.sample(150,random_state=1); bad=0; worst=0
def rows(s,T):
    m=dt.datetime.fromtimestamp(T*60,dt.timezone.utc); 
    z=zipfile.ZipFile(f'data/monthly/klines/{s}/1m/{s}-1m-{m:%Y-%m}.zip'); return {int(r['open_time'])//60000:r for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0])))}
for _,r in R.iterrows():
    s,T=r.s,int(r['T']); k=rows(s,T); F=lambda t,c:float(k[t][c]); t=T+int(r.p_t); e=T+int(r.p_e)
    if t-61 not in k: continue
    tr=[max(F(u,'high'),F(u-1,'close'))-min(F(u,'low'),F(u-1,'close')) for u in range(t-60,t)]
    S=min(F(u,'low') for u in range(t,e))-.5*sum(tr)/60; px=F(e,'open')
    for x in(-1,5,30):
        fill=None; paid=False
        for u in range(e,T+x):
            if u>=T: paid=True
            if F(u,'low')<=S: fill=min(F(u,'open'),S); break
        if fill is None: fill=F(T+x,'open'); paid=x>0
        n=fill/px-1-.002+(-r.rate*r.mark/px if paid else 0); d=abs(n-r[f'p_n{x}']); worst=max(worst,d); bad+=d>1e-9
print('сделок',len(R),'расхождений',bad,'макс',worst)
```

</details>

## Журнал сделок

Распаковка блока: `base64 -d | xz -d > trades.csv`, SHA-256 `76334ea26d6621555b34b56b7d2aba1d6cf0ee5fab92540dd431f060637ee058`. Поля p_g — ход цены до расходов и фандинга к выходу T+x, доли единицы.

<details><summary>trades.csv.xz, base64</summary>

```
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
```

</details>
