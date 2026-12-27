# 10.1 Лекція BACKTESTING, РИНОК FOREX, PROP TRADING · сверка

SM3-10-R · 09.04, 09.05. [Письменный модуль 11](../../../учебная-база/уроки/11.md) использует 40 выигрышей по 3R, 10 нулей и 50 потерь по 1R. Получается +70R. В [28:33–28:52](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1713s) и на слайде другой условный пример, 45 × 3 − 55 = +80R. Противоречия в арифметике нет. Это два набора предположений, а не история 200 исполнений.

[29:34–30:03](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1774s) — переход к 80% и затем 8000 долларов при фиксированных 100 долларах на R. Для такого перевода в проценты нужен постоянный R в 1% начальной базы и отсутствие иных потоков и издержек. При пересчёте риска от текущего капитала произведение множителей заменяет простую сумму. Условный пример с +1% и −1% от текущей базы даёт 0,9999 исходного капитала. Нулевая сумма процентов не вернула баланс. При ненулевых комиссиях даже нулевые сделки нужно пересчитывать.

**Проверка.** По каждой попытке хранить базу, риск в деньгах, фактический результат, издержки, пропуски и календарный период. Сверять восстановленный итог с движением баланса. Любое несоответствие сверх точности округления требует остановить интерпретацию процентов. Достаточность ста наблюдений для переноса на другой режим не показана. Тест на новых периодах с разбивкой по сессиям. Не выдавать положительный учебный итог за доходность.

[03:16–03:36](https://www.youtube.com/watch?v=7KOzQnpRftg&t=196s) — обещаны два следующих практических разбора, крипта и Forex. [В 10.2](c-FV4g2Q7O4.md) обещание повторено. Требуются самостоятельные записи или подтверждение их отсутствия.

[Видео](https://www.youtube.com/watch?v=7KOzQnpRftg) · [SRT](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt) · [реестр](../Реестр.md) · [журнал](../Ревизия.md). Курс Хомяка, 24.12.2026 — дата сверки. Дата записи не установлена. После 00:49:49,640 фактическую длину остатка проверить в плеере.

## R9 · SM3-10-PATH · 09.03, 09.06 · 24.12.2026

**Что неизвестно даже при точном итоге.** В [11](../../../учебная-база/уроки/11.md) автор предлагает проверить не менее ста сделок и оптимизировать параметры. Указывает, что история может расходиться с практикой. В [21:47–22:31](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1307s) обсуждается ускоренный просмотр и серия из трёх стопов. На слайде 28:42 другой состав исходов. Используем только письменный пример для следующей арифметической проверки.

При постоянной единице R, без издержек и ограничений построены две последовательности. Проверено суммированием и отслеживанием максимального падения от достигнутого максимума, начиная с нуля.

| Порядок тех же ста результатов | Итог | Наибольшая просадка | Серия потерь подряд |
|---|---:|---:|---:|
| Десять повторов блока (+3, −1, +3, −1, +3, −1, +3, −1, −1, 0) | +70R | 2R | 2 |
| Сначала 50 потерь, затем 10 нулей, затем 40 выигрышей | +70R | 50R | 50 |

Это два искусственных порядка, не оценка вероятности просадки и не доходность. При одинаковой сводке максимальные просадки различаются в 25 раз. Неизвестны реальные очередность, календарь и совместное время позиций. Из ста итогов без дат нельзя восстановить факт срабатывания дневной остановки. Если включить остановку, может измениться даже набор сделок.

**Проверка.** Сохранить порядок сигналов и группировку по одной рыночной истории, считать пересекающиеся позиции отдельно. Повторить с заранее фиксированным порядком доступа к данным, остановками и журналом того, что было пропущено. Отдельно выделить дни разработки и проверки параметров. На новых периодах сравнивать результат на исходный сигнал, максимальную просадку, количество пропущенных возможностей и устойчивость между режимами. Если преимущество есть только при перестановке событий или выборе параметров на том же участке, доказательство не принимается.

## R10 · SM3-10-ASIA · 03.05, 09.05 · 24.12.2026

[12.1](../../../учебная-база/уроки/12.1.md) задаёт Азию 03:00–12:00 UTC+2 и Франкфурт с 09:00. [12.2](../../../учебная-база/уроки/12.2.md) определяет ASH и ASL как максимум и минимум Азии. На [12.2 №1](../../../учебная-база/img/file_00000000d1c471f48c35841d09cf7890.png) дан цикл, на [12.3 №1](../../../учебная-база/img/file_0000000084e0720ab55cba6d46f62705.png) из [12.3](../../../учебная-база/уроки/12.3.md) периоды идут друг за другом. Модель Judas Swing предполагает тест уже известной границы во Франкфурте. Если в 09:00 взять итоговый максимум до полудня, в оценку попадут три часа будущего. Более того, цена не может быть строго выше максимума, включающего эту же цену.

[43:34–44:14](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2614s) — полная длительность и настраиваемая разметка. [44:34–45:26](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2674s) — в работе автор ограничивает Азию окном 03:00–07:00 по Украине. [45:34–46:16](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2734s) — выделяет первый час Франкфурта, сам не торгует его из-за частых стопов по личным наблюдениям. Журнал не представлен. Различие окон объясняет рисунок, не доказывая эффективность.

**Проверка на двух продолжениях.** К 07:00 максимум 100, к 09:00 тот же, в 09:15 цена 101. В одной версии после 10:00 цена падает, во второй в 11:30 вырастает до 104. В 09:15 пересечение 100 известно в обоих случаях. Окончательный максимум периода до полудня неизвестен. Меняем только будущее. Если вывод на 09:15 изменился, проверка провалена. Сравнить фиксированный диапазон до 07:00 с максимумом до проверяемого бара. Полную сессию использовать после её завершения. Для переноса на крипту сравнить с другими окнами равной длины при близкой волатильности, включая продолжение без возврата, оба выноса, пропуски и расходы. Отвергнуть особую роль сессии без устойчивого отличия на новых днях.

[Календарь из 12.1](https://www.forexfactory.com/calendar) напрямую не открылся. В поисковом представлении видны часовой пояс, предупреждение об изменениях времени, факт, прогноз и прошлое значение. Версия на дату урока не установлена. При повторе разделить расписание до события, момент получения результата и последующие поправки. Рекламные тезисы о предсказуемости рынка и выгодах проп-компаний не проверены.

**Сверка часов.** На JPG 28:42 внутренний плеер показывает 28:43 и остаток 21:11. [Таблица расхождений](c-FV4g2Q7O4.md). Исходную карту времени по именам файлов не сдвигали.

## R19 · Разные графики и разные выборки · 25.12.2026

### SM3-10-SMT · 02.04, 04.03, 06.05, 07.05

**Первоисточник.** [38:09–39:37](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2289s), №721–750. Автор объясняет SMT на предполагаемом расхождении BTC. Спот уже снял уровень, фьючерс ещё нет. Тот, кто смотрит только второй график, может ждать до разворота. Приоритет спота и объяснение объёмом принадлежат автору. Биржа, вид контракта, единица объёма и ряд сделок не даны. В [39:37–40:57](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2377s) он сопоставляет минимум евро с максимумом DXY 19 февраля в 16:00 и 20 февраля в 10:00. По рассказу обновлён только максимум индекса, затем индекс вниз и евро вверх. Несмотря на слово о прямой связи, экстремумы выбраны противоположные. Ни причинность, ни год и пояс этого примера по одному рассказу не установлены. Единственный JPG 10.1 относится к другому фрагменту.

**Что проверять до отбора.** По каждому рынку заранее отметить собственный подтверждённый уровень, сторону, тип цены, инструмент, шаг и допустимое окно сопоставления. Одинаковая абсолютная цена не обязательна. Различать время сделки и получения сообщения, наличие пропуска, базис и изменение базиса. Нужен полный перечень событий обоих потоков, в том числе только на споте, только на контракте, на обоих и сопоставимые интервалы без выхода. Отсутствие данных выделить отдельно. Если отобрать только фьючерсные свипы, потеряем именно случай, о котором предупреждает автор. Ни расхождение, ни свип сами по себе не означают BOS.

**Простой контроль.** Начать с одного фьючерса. На том же перечне окон сравнить добавление синхронного спота и версию с задержанной доставкой того же сообщения. Если второе наблюдение пришло позже решения, оно годится для разбора ошибки, но не для исправления прошлого. Пример против гипотезы — оба экстремума обновлены одновременно, а запоздала только доставка одного потока. При неполной истории или истечении окна закончить ожидание с указанием причины. На новых днях считать восстановленные своевременные предупреждения, ложные тревоги и задержку при одном бюджете внимания. Отказаться от приоритета спота, если выигрыш исчезает после согласования часов, базиса и ликвидности или не превосходит простой контроль. Это проверка пропусков, предсказательная сила неизвестна.

### SM3-10-SET · 03.05, 09.02, 09.05, 09.06

- [17:30–23:30](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1050s) и [25:20–31:55](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1520s). При двух попытках в неделю на сто нужно около 50 недель по календарю. Ускорение просмотра не меняет набор рыночных дней. На [28:42](../../../курс-кадры/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING/00-28-42.jpg) внутри плеера 28:43, слайд действительно приравнивает плюс на истории к преимуществу. [Модуль 11](../../../учебная-база/уроки/11.md) оговаривает ограничения. Неравенство со средними фактическими выигрышами и потерями в одних единицах описывает знак среднего этой выборки. При подстановке плановой цели вместо результата, ненулевых затратах или подборе параметров вывод о будущих случаях не следует. Поправка с 80 до 60 в речи условна, как и деление надвое из [9](RpnkUvV5EG4.md).
- [32:00–38:04](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1920s) и [10.2, 10:55–15:40](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=655s) различают сбор идей по всем часам и оценку собственной доступности. В примере 50/30/20 нет числа наблюдавшихся часов, всех возможностей и результатов по группам. Контрпример для выбора окна — 50 событий за 100 часов и 20 за 20 дают 0,5 и 1 событие в час. Даже большая частота не измеряет качество. Учитывать пересечение сессий по одному ID.
- [43:30–49:49](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2610s) уточняет личные окна. Автор наблюдает Франкфурт, но пропускает из-за повторных выносов в Лондоне. Украинские часы на его графике сохраняются и в Варшаве. Расписание человека, активность рынка и доступность данных Енота — разные признаки. Для проверки заранее закрепить часы, собрать также дни без событий, сопоставить с полным периодом по новым датам при одной версии правил и издержек. Отклонить фильтр, если преимущество даёт только подбор часов на прошлых победах.

№1–961, 00:00:00,410–00:49:49,640. Текст полностью, 1 JPG повторно. Начало до титров, 451 промежуток с учётом начала, конец записи, звук и движение курсора не проверены. [01:32–06:59](https://www.youtube.com/watch?v=7KOzQnpRftg&t=92s), 12:01–14:13 и 35:28–37:00 дают ориентиры для поиска привата, гайдов и двух будущих разборов. Условия доступа и предположения о выплатах в 15:00–16:50 не приняты за проверенные правила.

## Наблюдения по времени

Сопоставление по целой секунде в имени или на счётчике. Номер указывает пересечение по времени, смысловую связь проверять отдельно. Между точками изменения не исключены.

| Видео | Изображение | SRT | Видно и ограничения |
|---|---|---|---|
| [00:28:42](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1722s) | [00-28-42.jpg](../../../курс-кадры/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING/00-28-42.jpg) | [№545](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L2177-L2179) | Расчёт 45 × 3 − 55 = 80R на слайде. Условия исполнения и комиссии не показаны. |

## Карта реплик и промежутков

961 интервалов SRT (00:44:15,355), 451 промежутков без титров (00:05:34,285). Сумма от 00:00 до 00:49:49,640 проверена по миллисекундам. Каждая строка включает начало и исключает конец. Колонка «До» ведёт к началу предыдущего промежутка без титров, включая паузу от нуля. Переходы YouTube округлены вниз до секунды. Ссылка в заголовке открывает строки исходного SRT.

● — автоматический поиск возможных указаний на экран. Есть пропуски и ложные совпадения. Вся временная шкала открыта для сплошной проверки со звуком. Наличие ссылки не означает просмотра.

### 00:00:00 · [1–100](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L1-L399)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|1|[410](https://www.youtube.com/watch?v=7KOzQnpRftg&t=0s)|[00:00:00,410](https://www.youtube.com/watch?v=7KOzQnpRftg&t=0s)|00:00:03,130||
|2|[560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=3s)|[00:00:03,690](https://www.youtube.com/watch?v=7KOzQnpRftg&t=3s)|00:00:07,490||
|3|—|[00:00:07,490](https://www.youtube.com/watch?v=7KOzQnpRftg&t=7s)|00:00:11,930||
|4|—|[00:00:11,930](https://www.youtube.com/watch?v=7KOzQnpRftg&t=11s)|00:00:16,250||
|5|[260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=16s)|[00:00:16,510](https://www.youtube.com/watch?v=7KOzQnpRftg&t=16s)|00:00:19,310||
|6|[900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=19s)|[00:00:20,210](https://www.youtube.com/watch?v=7KOzQnpRftg&t=20s)|00:00:23,470||
|7|—|[00:00:23,470](https://www.youtube.com/watch?v=7KOzQnpRftg&t=23s)|00:00:23,910||
|8|[940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=23s)|[00:00:24,850](https://www.youtube.com/watch?v=7KOzQnpRftg&t=24s)|00:00:27,090||
|9|—|[00:00:27,090](https://www.youtube.com/watch?v=7KOzQnpRftg&t=27s)|00:00:29,470||
|10|[1480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=29s)|[00:00:30,950](https://www.youtube.com/watch?v=7KOzQnpRftg&t=30s)|00:00:35,930||
|11|—|[00:00:35,930](https://www.youtube.com/watch?v=7KOzQnpRftg&t=35s)|00:00:36,470||
|12|[240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=36s)|[00:00:36,710](https://www.youtube.com/watch?v=7KOzQnpRftg&t=36s)|00:00:41,950|●|
|13|—|[00:00:41,950](https://www.youtube.com/watch?v=7KOzQnpRftg&t=41s)|00:00:44,410||
|14|[240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=44s)|[00:00:44,650](https://www.youtube.com/watch?v=7KOzQnpRftg&t=44s)|00:00:47,570|●|
|15|[420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=47s)|[00:00:47,990](https://www.youtube.com/watch?v=7KOzQnpRftg&t=47s)|00:00:52,910||
|16|—|[00:00:52,910](https://www.youtube.com/watch?v=7KOzQnpRftg&t=52s)|00:00:55,950||
|17|—|[00:00:55,950](https://www.youtube.com/watch?v=7KOzQnpRftg&t=55s)|00:00:56,950||
|18|[760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=56s)|[00:00:57,710](https://www.youtube.com/watch?v=7KOzQnpRftg&t=57s)|00:01:03,790||
|19|[140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=63s)|[00:01:03,930](https://www.youtube.com/watch?v=7KOzQnpRftg&t=63s)|00:01:08,190||
|20|—|[00:01:08,190](https://www.youtube.com/watch?v=7KOzQnpRftg&t=68s)|00:01:13,530||
|21|—|[00:01:13,530](https://www.youtube.com/watch?v=7KOzQnpRftg&t=73s)|00:01:19,450||
|22|[1040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=79s)|[00:01:20,490](https://www.youtube.com/watch?v=7KOzQnpRftg&t=80s)|00:01:23,070||
|23|—|[00:01:23,070](https://www.youtube.com/watch?v=7KOzQnpRftg&t=83s)|00:01:26,830||
|24|—|[00:01:26,830](https://www.youtube.com/watch?v=7KOzQnpRftg&t=86s)|00:01:29,630||
|25|—|[00:01:29,630](https://www.youtube.com/watch?v=7KOzQnpRftg&t=89s)|00:01:31,470||
|26|[1020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=91s)|[00:01:32,490](https://www.youtube.com/watch?v=7KOzQnpRftg&t=92s)|00:01:36,830||
|27|—|[00:01:36,830](https://www.youtube.com/watch?v=7KOzQnpRftg&t=96s)|00:01:38,790||
|28|—|[00:01:38,790](https://www.youtube.com/watch?v=7KOzQnpRftg&t=98s)|00:01:40,930||
|29|[760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=100s)|[00:01:41,690](https://www.youtube.com/watch?v=7KOzQnpRftg&t=101s)|00:01:45,390||
|30|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=105s)|[00:01:45,490](https://www.youtube.com/watch?v=7KOzQnpRftg&t=105s)|00:01:47,950||
|31|—|[00:01:47,950](https://www.youtube.com/watch?v=7KOzQnpRftg&t=107s)|00:01:51,570||
|32|—|[00:01:51,570](https://www.youtube.com/watch?v=7KOzQnpRftg&t=111s)|00:01:52,030||
|33|[360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=112s)|[00:01:52,390](https://www.youtube.com/watch?v=7KOzQnpRftg&t=112s)|00:01:55,570||
|34|—|[00:01:55,570](https://www.youtube.com/watch?v=7KOzQnpRftg&t=115s)|00:02:00,630||
|35|—|[00:02:00,630](https://www.youtube.com/watch?v=7KOzQnpRftg&t=120s)|00:02:03,610||
|36|—|[00:02:03,610](https://www.youtube.com/watch?v=7KOzQnpRftg&t=123s)|00:02:07,270||
|37|[840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=127s)|[00:02:08,110](https://www.youtube.com/watch?v=7KOzQnpRftg&t=128s)|00:02:12,010||
|38|—|[00:02:12,010](https://www.youtube.com/watch?v=7KOzQnpRftg&t=132s)|00:02:16,650||
|39|—|[00:02:16,650](https://www.youtube.com/watch?v=7KOzQnpRftg&t=136s)|00:02:18,870||
|40|[940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=138s)|[00:02:19,810](https://www.youtube.com/watch?v=7KOzQnpRftg&t=139s)|00:02:22,350||
|41|—|[00:02:22,350](https://www.youtube.com/watch?v=7KOzQnpRftg&t=142s)|00:02:24,650||
|42|—|[00:02:24,650](https://www.youtube.com/watch?v=7KOzQnpRftg&t=144s)|00:02:26,050||
|43|[2380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=146s)|[00:02:28,430](https://www.youtube.com/watch?v=7KOzQnpRftg&t=148s)|00:02:32,470||
|44|—|[00:02:32,470](https://www.youtube.com/watch?v=7KOzQnpRftg&t=152s)|00:02:36,970||
|45|—|[00:02:36,970](https://www.youtube.com/watch?v=7KOzQnpRftg&t=156s)|00:02:42,670|●|
|46|[1060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=162s)|[00:02:43,730](https://www.youtube.com/watch?v=7KOzQnpRftg&t=163s)|00:02:46,910||
|47|—|[00:02:46,910](https://www.youtube.com/watch?v=7KOzQnpRftg&t=166s)|00:02:49,190||
|48|—|[00:02:49,190](https://www.youtube.com/watch?v=7KOzQnpRftg&t=169s)|00:02:53,210||
|49|—|[00:02:53,210](https://www.youtube.com/watch?v=7KOzQnpRftg&t=173s)|00:02:56,350||
|50|—|[00:02:56,350](https://www.youtube.com/watch?v=7KOzQnpRftg&t=176s)|00:02:59,590||
|51|—|[00:02:59,590](https://www.youtube.com/watch?v=7KOzQnpRftg&t=179s)|00:03:01,070||
|52|[260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=181s)|[00:03:01,330](https://www.youtube.com/watch?v=7KOzQnpRftg&t=181s)|00:03:04,370||
|53|—|[00:03:04,370](https://www.youtube.com/watch?v=7KOzQnpRftg&t=184s)|00:03:08,390||
|54|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=188s)|[00:03:08,470](https://www.youtube.com/watch?v=7KOzQnpRftg&t=188s)|00:03:11,430||
|55|—|[00:03:11,430](https://www.youtube.com/watch?v=7KOzQnpRftg&t=191s)|00:03:14,790||
|56|—|[00:03:14,790](https://www.youtube.com/watch?v=7KOzQnpRftg&t=194s)|00:03:16,450||
|57|—|[00:03:16,450](https://www.youtube.com/watch?v=7KOzQnpRftg&t=196s)|00:03:19,290||
|58|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=199s)|[00:03:19,450](https://www.youtube.com/watch?v=7KOzQnpRftg&t=199s)|00:03:21,690||
|59|—|[00:03:21,690](https://www.youtube.com/watch?v=7KOzQnpRftg&t=201s)|00:03:23,570||
|60|—|[00:03:23,570](https://www.youtube.com/watch?v=7KOzQnpRftg&t=203s)|00:03:27,210|●|
|61|—|[00:03:27,210](https://www.youtube.com/watch?v=7KOzQnpRftg&t=207s)|00:03:29,870||
|62|—|[00:03:29,870](https://www.youtube.com/watch?v=7KOzQnpRftg&t=209s)|00:03:32,890||
|63|—|[00:03:32,890](https://www.youtube.com/watch?v=7KOzQnpRftg&t=212s)|00:03:36,230||
|64|—|[00:03:36,230](https://www.youtube.com/watch?v=7KOzQnpRftg&t=216s)|00:03:39,670|●|
|65|—|[00:03:39,670](https://www.youtube.com/watch?v=7KOzQnpRftg&t=219s)|00:03:41,890||
|66|—|[00:03:41,890](https://www.youtube.com/watch?v=7KOzQnpRftg&t=221s)|00:03:47,590||
|67|—|[00:03:47,590](https://www.youtube.com/watch?v=7KOzQnpRftg&t=227s)|00:03:49,230||
|68|—|[00:03:49,230](https://www.youtube.com/watch?v=7KOzQnpRftg&t=229s)|00:03:51,110||
|69|—|[00:03:51,110](https://www.youtube.com/watch?v=7KOzQnpRftg&t=231s)|00:03:55,850||
|70|—|[00:03:55,850](https://www.youtube.com/watch?v=7KOzQnpRftg&t=235s)|00:03:56,250||
|71|[620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=236s)|[00:03:56,870](https://www.youtube.com/watch?v=7KOzQnpRftg&t=236s)|00:04:00,910||
|72|—|[00:04:00,910](https://www.youtube.com/watch?v=7KOzQnpRftg&t=240s)|00:04:04,030||
|73|—|[00:04:04,030](https://www.youtube.com/watch?v=7KOzQnpRftg&t=244s)|00:04:08,010|●|
|74|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=248s)|[00:04:08,170](https://www.youtube.com/watch?v=7KOzQnpRftg&t=248s)|00:04:10,610|●|
|75|—|[00:04:10,610](https://www.youtube.com/watch?v=7KOzQnpRftg&t=250s)|00:04:13,250||
|76|—|[00:04:13,250](https://www.youtube.com/watch?v=7KOzQnpRftg&t=253s)|00:04:16,550|●|
|77|[760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=256s)|[00:04:17,310](https://www.youtube.com/watch?v=7KOzQnpRftg&t=257s)|00:04:18,570||
|78|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=258s)|[00:04:18,690](https://www.youtube.com/watch?v=7KOzQnpRftg&t=258s)|00:04:21,430||
|79|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=261s)|[00:04:21,510](https://www.youtube.com/watch?v=7KOzQnpRftg&t=261s)|00:04:21,990||
|80|[820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=261s)|[00:04:22,810](https://www.youtube.com/watch?v=7KOzQnpRftg&t=262s)|00:04:24,770||
|81|—|[00:04:24,770](https://www.youtube.com/watch?v=7KOzQnpRftg&t=264s)|00:04:29,830||
|82|—|[00:04:29,830](https://www.youtube.com/watch?v=7KOzQnpRftg&t=269s)|00:04:34,790||
|83|—|[00:04:34,790](https://www.youtube.com/watch?v=7KOzQnpRftg&t=274s)|00:04:41,990|●|
|84|—|[00:04:41,990](https://www.youtube.com/watch?v=7KOzQnpRftg&t=281s)|00:04:44,470||
|85|—|[00:04:44,470](https://www.youtube.com/watch?v=7KOzQnpRftg&t=284s)|00:04:47,890||
|86|—|[00:04:47,890](https://www.youtube.com/watch?v=7KOzQnpRftg&t=287s)|00:04:48,570|●|
|87|[1160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=288s)|[00:04:49,730](https://www.youtube.com/watch?v=7KOzQnpRftg&t=289s)|00:04:52,050||
|88|—|[00:04:52,050](https://www.youtube.com/watch?v=7KOzQnpRftg&t=292s)|00:04:55,450||
|89|[560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=295s)|[00:04:56,010](https://www.youtube.com/watch?v=7KOzQnpRftg&t=296s)|00:05:00,690||
|90|[320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=300s)|[00:05:01,010](https://www.youtube.com/watch?v=7KOzQnpRftg&t=301s)|00:05:03,110||
|91|—|[00:05:03,110](https://www.youtube.com/watch?v=7KOzQnpRftg&t=303s)|00:05:03,870||
|92|[760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=303s)|[00:05:04,630](https://www.youtube.com/watch?v=7KOzQnpRftg&t=304s)|00:05:08,770||
|93|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=308s)|[00:05:08,950](https://www.youtube.com/watch?v=7KOzQnpRftg&t=308s)|00:05:13,250||
|94|—|[00:05:13,250](https://www.youtube.com/watch?v=7KOzQnpRftg&t=313s)|00:05:15,030||
|95|[200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=315s)|[00:05:15,230](https://www.youtube.com/watch?v=7KOzQnpRftg&t=315s)|00:05:17,270||
|96|[420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=317s)|[00:05:17,690](https://www.youtube.com/watch?v=7KOzQnpRftg&t=317s)|00:05:24,510||
|97|—|[00:05:24,510](https://www.youtube.com/watch?v=7KOzQnpRftg&t=324s)|00:05:28,690||
|98|—|[00:05:28,690](https://www.youtube.com/watch?v=7KOzQnpRftg&t=328s)|00:05:30,770||
|99|[1400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=330s)|[00:05:32,170](https://www.youtube.com/watch?v=7KOzQnpRftg&t=332s)|00:05:34,870||
|100|—|[00:05:34,870](https://www.youtube.com/watch?v=7KOzQnpRftg&t=334s)|00:05:40,430||

### 00:05:40 · [101–200](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L401-L799)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|101|—|[00:05:40,430](https://www.youtube.com/watch?v=7KOzQnpRftg&t=340s)|00:05:40,930||
|102|[200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=340s)|[00:05:41,130](https://www.youtube.com/watch?v=7KOzQnpRftg&t=341s)|00:05:44,270||
|103|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=344s)|[00:05:44,370](https://www.youtube.com/watch?v=7KOzQnpRftg&t=344s)|00:05:47,550||
|104|—|[00:05:47,550](https://www.youtube.com/watch?v=7KOzQnpRftg&t=347s)|00:05:48,230||
|105|[1060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=348s)|[00:05:49,290](https://www.youtube.com/watch?v=7KOzQnpRftg&t=349s)|00:05:52,630||
|106|—|[00:05:52,630](https://www.youtube.com/watch?v=7KOzQnpRftg&t=352s)|00:06:00,250||
|107|—|[00:06:00,250](https://www.youtube.com/watch?v=7KOzQnpRftg&t=360s)|00:06:04,790||
|108|—|[00:06:04,790](https://www.youtube.com/watch?v=7KOzQnpRftg&t=364s)|00:06:09,170||
|109|—|[00:06:09,170](https://www.youtube.com/watch?v=7KOzQnpRftg&t=369s)|00:06:11,310||
|110|[640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=371s)|[00:06:11,950](https://www.youtube.com/watch?v=7KOzQnpRftg&t=371s)|00:06:16,230||
|111|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=376s)|[00:06:16,310](https://www.youtube.com/watch?v=7KOzQnpRftg&t=376s)|00:06:19,950||
|112|—|[00:06:19,950](https://www.youtube.com/watch?v=7KOzQnpRftg&t=379s)|00:06:22,090||
|113|—|[00:06:22,090](https://www.youtube.com/watch?v=7KOzQnpRftg&t=382s)|00:06:25,110||
|114|—|[00:06:25,110](https://www.youtube.com/watch?v=7KOzQnpRftg&t=385s)|00:06:25,910||
|115|[1980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=385s)|[00:06:27,890](https://www.youtube.com/watch?v=7KOzQnpRftg&t=387s)|00:06:30,810||
|116|—|[00:06:30,810](https://www.youtube.com/watch?v=7KOzQnpRftg&t=390s)|00:06:32,950||
|117|[1400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=392s)|[00:06:34,350](https://www.youtube.com/watch?v=7KOzQnpRftg&t=394s)|00:06:37,510||
|118|[360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=397s)|[00:06:37,870](https://www.youtube.com/watch?v=7KOzQnpRftg&t=397s)|00:06:39,910||
|119|—|[00:06:39,910](https://www.youtube.com/watch?v=7KOzQnpRftg&t=399s)|00:06:43,170||
|120|—|[00:06:43,170](https://www.youtube.com/watch?v=7KOzQnpRftg&t=403s)|00:06:46,330|●|
|121|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=406s)|[00:06:46,430](https://www.youtube.com/watch?v=7KOzQnpRftg&t=406s)|00:06:48,850||
|122|—|[00:06:48,850](https://www.youtube.com/watch?v=7KOzQnpRftg&t=408s)|00:06:50,970||
|123|[260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=410s)|[00:06:51,230](https://www.youtube.com/watch?v=7KOzQnpRftg&t=411s)|00:06:54,550||
|124|[320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=414s)|[00:06:54,870](https://www.youtube.com/watch?v=7KOzQnpRftg&t=414s)|00:06:59,250||
|125|—|[00:06:59,250](https://www.youtube.com/watch?v=7KOzQnpRftg&t=419s)|00:07:00,930||
|126|—|[00:07:00,930](https://www.youtube.com/watch?v=7KOzQnpRftg&t=420s)|00:07:05,290||
|127|—|[00:07:05,290](https://www.youtube.com/watch?v=7KOzQnpRftg&t=425s)|00:07:06,290||
|128|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=426s)|[00:07:06,410](https://www.youtube.com/watch?v=7KOzQnpRftg&t=426s)|00:07:07,470||
|129|[840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=427s)|[00:07:08,310](https://www.youtube.com/watch?v=7KOzQnpRftg&t=428s)|00:07:11,550||
|130|—|[00:07:11,550](https://www.youtube.com/watch?v=7KOzQnpRftg&t=431s)|00:07:12,330||
|131|[1160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=432s)|[00:07:13,490](https://www.youtube.com/watch?v=7KOzQnpRftg&t=433s)|00:07:17,030||
|132|—|[00:07:17,030](https://www.youtube.com/watch?v=7KOzQnpRftg&t=437s)|00:07:19,570||
|133|—|[00:07:19,570](https://www.youtube.com/watch?v=7KOzQnpRftg&t=439s)|00:07:20,210||
|134|[1080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=440s)|[00:07:21,290](https://www.youtube.com/watch?v=7KOzQnpRftg&t=441s)|00:07:23,850|●|
|135|—|[00:07:23,850](https://www.youtube.com/watch?v=7KOzQnpRftg&t=443s)|00:07:26,850|●|
|136|—|[00:07:26,850](https://www.youtube.com/watch?v=7KOzQnpRftg&t=446s)|00:07:28,210||
|137|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=448s)|[00:07:28,370](https://www.youtube.com/watch?v=7KOzQnpRftg&t=448s)|00:07:31,610||
|138|—|[00:07:31,610](https://www.youtube.com/watch?v=7KOzQnpRftg&t=451s)|00:07:36,790||
|139|[40](https://www.youtube.com/watch?v=7KOzQnpRftg&t=456s)|[00:07:36,830](https://www.youtube.com/watch?v=7KOzQnpRftg&t=456s)|00:07:39,430||
|140|—|[00:07:39,430](https://www.youtube.com/watch?v=7KOzQnpRftg&t=459s)|00:07:43,730||
|141|—|[00:07:43,730](https://www.youtube.com/watch?v=7KOzQnpRftg&t=463s)|00:07:47,310||
|142|[940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=467s)|[00:07:48,250](https://www.youtube.com/watch?v=7KOzQnpRftg&t=468s)|00:07:49,890||
|143|[2980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=469s)|[00:07:52,870](https://www.youtube.com/watch?v=7KOzQnpRftg&t=472s)|00:07:55,870||
|144|—|[00:07:55,870](https://www.youtube.com/watch?v=7KOzQnpRftg&t=475s)|00:07:58,090||
|145|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=478s)|[00:07:58,170](https://www.youtube.com/watch?v=7KOzQnpRftg&t=478s)|00:08:01,030||
|146|[60](https://www.youtube.com/watch?v=7KOzQnpRftg&t=481s)|[00:08:01,090](https://www.youtube.com/watch?v=7KOzQnpRftg&t=481s)|00:08:05,930||
|147|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=485s)|[00:08:06,050](https://www.youtube.com/watch?v=7KOzQnpRftg&t=486s)|00:08:08,050||
|148|[920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=488s)|[00:08:08,970](https://www.youtube.com/watch?v=7KOzQnpRftg&t=488s)|00:08:09,910||
|149|[2690](https://www.youtube.com/watch?v=7KOzQnpRftg&t=489s)|[00:08:12,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=492s)|00:08:15,360||
|150|—|[00:08:15,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=495s)|00:08:16,040|●|
|151|—|[00:08:16,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=496s)|00:08:18,900||
|152|—|[00:08:18,900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=498s)|00:08:21,380||
|153|—|[00:08:21,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=501s)|00:08:22,700||
|154|[400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=502s)|[00:08:23,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=503s)|00:08:24,920||
|155|—|[00:08:24,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=504s)|00:08:27,380||
|156|[1560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=507s)|[00:08:28,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=508s)|00:08:33,100||
|157|—|[00:08:33,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=513s)|00:08:34,860||
|158|[860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=514s)|[00:08:35,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=515s)|00:08:40,840||
|159|—|[00:08:40,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=520s)|00:08:46,020||
|160|—|[00:08:46,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=526s)|00:08:50,000||
|161|—|[00:08:50,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=530s)|00:08:54,580||
|162|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=534s)|[00:08:54,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=534s)|00:08:57,260||
|163|[20](https://www.youtube.com/watch?v=7KOzQnpRftg&t=537s)|[00:08:57,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=537s)|00:08:58,560||
|164|[400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=538s)|[00:08:58,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=538s)|00:09:00,200||
|165|[240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=540s)|[00:09:00,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=540s)|00:09:06,740||
|166|—|[00:09:06,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=546s)|00:09:11,400||
|167|—|[00:09:11,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=551s)|00:09:13,540|●|
|168|—|[00:09:13,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=553s)|00:09:15,160||
|169|[520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=555s)|[00:09:15,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=555s)|00:09:17,800||
|170|[700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=557s)|[00:09:18,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=558s)|00:09:25,820||
|171|[40](https://www.youtube.com/watch?v=7KOzQnpRftg&t=565s)|[00:09:25,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=565s)|00:09:29,460||
|172|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=569s)|[00:09:29,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=569s)|00:09:34,360||
|173|[1080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=574s)|[00:09:35,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=575s)|00:09:37,940||
|174|—|[00:09:37,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=577s)|00:09:38,440||
|175|[820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=578s)|[00:09:39,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=579s)|00:09:42,800||
|176|—|[00:09:42,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=582s)|00:09:43,780||
|177|[1400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=583s)|[00:09:45,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=585s)|00:09:46,800||
|178|[4760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=586s)|[00:09:51,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=591s)|00:09:53,200||
|179|—|[00:09:53,200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=593s)|00:09:55,680||
|180|—|[00:09:55,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=595s)|00:09:56,040||
|181|[2080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=596s)|[00:09:58,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=598s)|00:10:02,060||
|182|—|[00:10:02,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=602s)|00:10:04,700||
|183|[380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=604s)|[00:10:05,080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=605s)|00:10:05,940||
|184|—|[00:10:05,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=605s)|00:10:08,460||
|185|—|[00:10:08,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=608s)|00:10:11,580||
|186|[240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=611s)|[00:10:11,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=611s)|00:10:13,980||
|187|[240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=613s)|[00:10:14,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=614s)|00:10:17,720||
|188|—|[00:10:17,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=617s)|00:10:20,060||
|189|—|[00:10:20,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=620s)|00:10:23,520||
|190|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=623s)|[00:10:23,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=623s)|00:10:25,840||
|191|—|[00:10:25,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=625s)|00:10:26,360||
|192|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=626s)|[00:10:26,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=626s)|00:10:30,720||
|193|—|[00:10:30,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=630s)|00:10:34,460||
|194|[380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=634s)|[00:10:34,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=634s)|00:10:36,860||
|195|[600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=636s)|[00:10:37,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=637s)|00:10:40,360||
|196|—|[00:10:40,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=640s)|00:10:43,160||
|197|—|[00:10:43,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=643s)|00:10:45,260||
|198|[540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=645s)|[00:10:45,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=645s)|00:10:46,320||
|199|[1680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=646s)|[00:10:48,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=648s)|00:10:51,540||
|200|—|[00:10:51,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=651s)|00:10:53,220||

### 00:10:54 · [201–300](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L801-L1199)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|201|[1060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=653s)|[00:10:54,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=654s)|00:10:58,340||
|202|—|[00:10:58,340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=658s)|00:10:58,720||
|203|—|[00:10:58,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=658s)|00:11:02,080||
|204|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=662s)|[00:11:02,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=662s)|00:11:05,820||
|205|—|[00:11:05,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=665s)|00:11:07,980||
|206|[1020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=667s)|[00:11:09,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=669s)|00:11:11,800|●|
|207|[360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=671s)|[00:11:12,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=672s)|00:11:15,260||
|208|—|[00:11:15,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=675s)|00:11:17,520|●|
|209|—|[00:11:17,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=677s)|00:11:19,640||
|210|[960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=679s)|[00:11:20,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=680s)|00:11:22,360||
|211|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=682s)|[00:11:22,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=682s)|00:11:25,980||
|212|—|[00:11:25,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=685s)|00:11:29,280||
|213|—|[00:11:29,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=689s)|00:11:30,340||
|214|[920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=690s)|[00:11:31,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=691s)|00:11:33,300||
|215|—|[00:11:33,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=693s)|00:11:36,140||
|216|[1720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=696s)|[00:11:37,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=697s)|00:11:40,620||
|217|[140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=700s)|[00:11:40,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=700s)|00:11:41,980||
|218|[580](https://www.youtube.com/watch?v=7KOzQnpRftg&t=701s)|[00:11:42,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=702s)|00:11:44,920||
|219|—|[00:11:44,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=704s)|00:11:46,600||
|220|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=706s)|[00:11:46,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=706s)|00:11:48,080||
|221|[460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=708s)|[00:11:48,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=708s)|00:11:50,480||
|222|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=710s)|[00:11:50,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=710s)|00:11:52,300||
|223|—|[00:11:52,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=712s)|00:11:54,600||
|224|[1100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=714s)|[00:11:55,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=715s)|00:11:57,960||
|225|[300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=717s)|[00:11:58,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=718s)|00:12:00,980||
|226|[800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=720s)|[00:12:01,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=721s)|00:12:02,480||
|227|[3030](https://www.youtube.com/watch?v=7KOzQnpRftg&t=722s)|[00:12:05,510](https://www.youtube.com/watch?v=7KOzQnpRftg&t=725s)|00:12:09,190||
|228|—|[00:12:09,190](https://www.youtube.com/watch?v=7KOzQnpRftg&t=729s)|00:12:09,610||
|229|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=729s)|[00:12:09,790](https://www.youtube.com/watch?v=7KOzQnpRftg&t=729s)|00:12:12,460||
|230|[350](https://www.youtube.com/watch?v=7KOzQnpRftg&t=732s)|[00:12:12,810](https://www.youtube.com/watch?v=7KOzQnpRftg&t=732s)|00:12:16,390||
|231|—|[00:12:16,390](https://www.youtube.com/watch?v=7KOzQnpRftg&t=736s)|00:12:20,190||
|232|—|[00:12:20,190](https://www.youtube.com/watch?v=7KOzQnpRftg&t=740s)|00:12:25,290||
|233|—|[00:12:25,290](https://www.youtube.com/watch?v=7KOzQnpRftg&t=745s)|00:12:26,270||
|234|[840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=746s)|[00:12:27,110](https://www.youtube.com/watch?v=7KOzQnpRftg&t=747s)|00:12:29,170||
|235|[680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=749s)|[00:12:29,850](https://www.youtube.com/watch?v=7KOzQnpRftg&t=749s)|00:12:31,150||
|236|[920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=751s)|[00:12:32,070](https://www.youtube.com/watch?v=7KOzQnpRftg&t=752s)|00:12:34,110||
|237|[360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=754s)|[00:12:34,470](https://www.youtube.com/watch?v=7KOzQnpRftg&t=754s)|00:12:36,030||
|238|[540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=756s)|[00:12:36,570](https://www.youtube.com/watch?v=7KOzQnpRftg&t=756s)|00:12:40,070||
|239|—|[00:12:40,070](https://www.youtube.com/watch?v=7KOzQnpRftg&t=760s)|00:12:41,070|●|
|240|[520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=761s)|[00:12:41,590](https://www.youtube.com/watch?v=7KOzQnpRftg&t=761s)|00:12:43,810|●|
|241|—|[00:12:43,810](https://www.youtube.com/watch?v=7KOzQnpRftg&t=763s)|00:12:44,190||
|242|[340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=764s)|[00:12:44,530](https://www.youtube.com/watch?v=7KOzQnpRftg&t=764s)|00:12:47,550||
|243|—|[00:12:47,550](https://www.youtube.com/watch?v=7KOzQnpRftg&t=767s)|00:12:48,410||
|244|—|[00:12:48,410](https://www.youtube.com/watch?v=7KOzQnpRftg&t=768s)|00:12:50,470||
|245|—|[00:12:50,470](https://www.youtube.com/watch?v=7KOzQnpRftg&t=770s)|00:12:52,570||
|246|—|[00:12:52,570](https://www.youtube.com/watch?v=7KOzQnpRftg&t=772s)|00:12:56,550||
|247|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=776s)|[00:12:56,670](https://www.youtube.com/watch?v=7KOzQnpRftg&t=776s)|00:12:59,730||
|248|[40](https://www.youtube.com/watch?v=7KOzQnpRftg&t=779s)|[00:12:59,770](https://www.youtube.com/watch?v=7KOzQnpRftg&t=779s)|00:13:00,450||
|249|[320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=780s)|[00:13:00,770](https://www.youtube.com/watch?v=7KOzQnpRftg&t=780s)|00:13:05,270||
|250|—|[00:13:05,270](https://www.youtube.com/watch?v=7KOzQnpRftg&t=785s)|00:13:05,530||
|251|[3080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=785s)|[00:13:08,610](https://www.youtube.com/watch?v=7KOzQnpRftg&t=788s)|00:13:10,810||
|252|[3170](https://www.youtube.com/watch?v=7KOzQnpRftg&t=790s)|[00:13:13,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=793s)|00:13:15,660||
|253|—|[00:13:15,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=795s)|00:13:16,400||
|254|[340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=796s)|[00:13:16,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=796s)|00:13:17,920|●|
|255|—|[00:13:17,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=797s)|00:13:18,060||
|256|—|[00:13:18,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=798s)|00:13:20,060|●|
|257|[600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=800s)|[00:13:20,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=800s)|00:13:22,460||
|258|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=802s)|[00:13:22,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=802s)|00:13:23,980||
|259|[420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=803s)|[00:13:24,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=804s)|00:13:25,700|●|
|260|[1160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=805s)|[00:13:26,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=806s)|00:13:29,240||
|261|—|[00:13:29,240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=809s)|00:13:29,580||
|262|[860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=809s)|[00:13:30,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=810s)|00:13:32,320||
|263|—|[00:13:32,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=812s)|00:13:32,880||
|264|[2610](https://www.youtube.com/watch?v=7KOzQnpRftg&t=812s)|[00:13:35,490](https://www.youtube.com/watch?v=7KOzQnpRftg&t=815s)|00:13:37,850||
|265|—|[00:13:37,850](https://www.youtube.com/watch?v=7KOzQnpRftg&t=817s)|00:13:40,630||
|266|[640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=820s)|[00:13:41,270](https://www.youtube.com/watch?v=7KOzQnpRftg&t=821s)|00:13:43,750||
|267|—|[00:13:43,750](https://www.youtube.com/watch?v=7KOzQnpRftg&t=823s)|00:13:47,690||
|268|—|[00:13:47,690](https://www.youtube.com/watch?v=7KOzQnpRftg&t=827s)|00:13:50,690||
|269|[940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=830s)|[00:13:51,630](https://www.youtube.com/watch?v=7KOzQnpRftg&t=831s)|00:13:52,550||
|270|[200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=832s)|[00:13:52,750](https://www.youtube.com/watch?v=7KOzQnpRftg&t=832s)|00:13:55,510||
|271|—|[00:13:55,510](https://www.youtube.com/watch?v=7KOzQnpRftg&t=835s)|00:13:58,850||
|272|[760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=838s)|[00:13:59,610](https://www.youtube.com/watch?v=7KOzQnpRftg&t=839s)|00:14:00,430||
|273|[60](https://www.youtube.com/watch?v=7KOzQnpRftg&t=840s)|[00:14:00,490](https://www.youtube.com/watch?v=7KOzQnpRftg&t=840s)|00:14:03,170||
|274|[1920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=843s)|[00:14:05,090](https://www.youtube.com/watch?v=7KOzQnpRftg&t=845s)|00:14:06,310||
|275|[980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=846s)|[00:14:07,290](https://www.youtube.com/watch?v=7KOzQnpRftg&t=847s)|00:14:07,910||
|276|[5990](https://www.youtube.com/watch?v=7KOzQnpRftg&t=847s)|[00:14:13,900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=853s)|00:14:16,340||
|277|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=856s)|[00:14:16,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=856s)|00:14:18,100||
|278|[1100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=858s)|[00:14:19,200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=859s)|00:14:22,920||
|279|—|[00:14:22,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=862s)|00:14:24,540||
|280|[480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=864s)|[00:14:25,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=865s)|00:14:28,360||
|281|—|[00:14:28,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=868s)|00:14:31,080||
|282|[1000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=871s)|[00:14:32,080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=872s)|00:14:35,240||
|283|[400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=875s)|[00:14:35,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=875s)|00:14:41,700||
|284|—|[00:14:41,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=881s)|00:14:43,500||
|285|—|[00:14:43,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=883s)|00:14:45,460||
|286|[360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=885s)|[00:14:45,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=885s)|00:14:47,280||
|287|[60](https://www.youtube.com/watch?v=7KOzQnpRftg&t=887s)|[00:14:47,340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=887s)|00:14:49,540||
|288|—|[00:14:49,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=889s)|00:14:53,240||
|289|—|[00:14:53,240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=893s)|00:14:54,980||
|290|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=894s)|[00:14:55,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=895s)|00:14:56,080||
|291|[60](https://www.youtube.com/watch?v=7KOzQnpRftg&t=896s)|[00:14:56,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=896s)|00:14:57,880||
|292|—|[00:14:57,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=897s)|00:14:58,860||
|293|[880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=898s)|[00:14:59,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=899s)|00:15:01,120|●|
|294|[920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=901s)|[00:15:02,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=902s)|00:15:04,200||
|295|[3420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=904s)|[00:15:07,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=907s)|00:15:09,000||
|296|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=909s)|[00:15:09,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=909s)|00:15:10,500||
|297|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=910s)|[00:15:10,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=910s)|00:15:13,880||
|298|—|[00:15:13,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=913s)|00:15:15,080||
|299|[700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=915s)|[00:15:15,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=915s)|00:15:17,420||
|300|—|[00:15:17,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=917s)|00:15:19,640||

### 00:15:19 · [301–400](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L1201-L1599)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|301|—|[00:15:19,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=919s)|00:15:23,620||
|302|—|[00:15:23,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=923s)|00:15:29,240||
|303|—|[00:15:29,240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=929s)|00:15:29,440||
|304|[260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=929s)|[00:15:29,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=929s)|00:15:31,840||
|305|—|[00:15:31,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=931s)|00:15:37,400||
|306|—|[00:15:37,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=937s)|00:15:41,160|●|
|307|[800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=941s)|[00:15:41,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=941s)|00:15:46,200||
|308|—|[00:15:46,200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=946s)|00:15:49,700||
|309|—|[00:15:49,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=949s)|00:15:52,960||
|310|—|[00:15:52,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=952s)|00:15:56,380||
|311|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=956s)|[00:15:56,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=956s)|00:15:59,420||
|312|—|[00:15:59,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=959s)|00:16:03,560||
|313|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=963s)|[00:16:03,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=963s)|00:16:05,480||
|314|—|[00:16:05,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=965s)|00:16:08,800|●|
|315|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=968s)|[00:16:08,900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=968s)|00:16:10,440||
|316|—|[00:16:10,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=970s)|00:16:13,840||
|317|—|[00:16:13,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=973s)|00:16:16,580||
|318|[860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=976s)|[00:16:17,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=977s)|00:16:20,480||
|319|—|[00:16:20,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=980s)|00:16:23,520||
|320|—|[00:16:23,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=983s)|00:16:25,980||
|321|[2040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=985s)|[00:16:28,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=988s)|00:16:32,660||
|322|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=992s)|[00:16:32,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=992s)|00:16:39,840||
|323|—|[00:16:39,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=999s)|00:16:40,460||
|324|[2180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1000s)|[00:16:42,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1002s)|00:16:47,640||
|325|—|[00:16:47,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1007s)|00:16:50,540||
|326|[60](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1010s)|[00:16:50,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1010s)|00:16:53,860||
|327|—|[00:16:53,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1013s)|00:16:54,280||
|328|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1014s)|[00:16:54,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1014s)|00:16:56,920||
|329|—|[00:16:56,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1016s)|00:16:59,460||
|330|—|[00:16:59,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1019s)|00:17:00,500||
|331|[2100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1020s)|[00:17:02,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1022s)|00:17:05,560||
|332|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1025s)|[00:17:05,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1025s)|00:17:06,859||
|333|[460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1026s)|[00:17:07,319](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1027s)|00:17:10,440||
|334|—|[00:17:10,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1030s)|00:17:11,079||
|335|[181](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1031s)|[00:17:11,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1031s)|00:17:15,119|●|
|336|—|[00:17:15,119](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1035s)|00:17:17,700|●|
|337|[340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1037s)|[00:17:18,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1038s)|00:17:21,359||
|338|[901](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1041s)|[00:17:22,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1042s)|00:17:24,339||
|339|[621](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1044s)|[00:17:24,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1044s)|00:17:28,720||
|340|—|[00:17:28,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1048s)|00:17:29,840||
|341|[560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1049s)|[00:17:30,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1050s)|00:17:36,700|●|
|342|—|[00:17:36,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1056s)|00:17:46,700||
|343|—|[00:17:46,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1066s)|00:17:50,140|●|
|344|—|[00:17:50,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1070s)|00:17:50,580||
|345|[300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1070s)|[00:17:50,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1070s)|00:17:53,460||
|346|—|[00:17:53,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1073s)|00:17:58,180||
|347|—|[00:17:58,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1078s)|00:17:59,720||
|348|—|[00:17:59,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1079s)|00:18:05,800||
|349|—|[00:18:05,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1085s)|00:18:09,160||
|350|—|[00:18:09,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1089s)|00:18:10,860||
|351|[860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1090s)|[00:18:11,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1091s)|00:18:13,360|●|
|352|—|[00:18:13,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1093s)|00:18:16,720||
|353|[2300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1096s)|[00:18:19,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1099s)|00:18:21,840||
|354|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1101s)|[00:18:22,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1102s)|00:18:24,960||
|355|—|[00:18:24,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1104s)|00:18:27,100||
|356|—|[00:18:27,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1107s)|00:18:30,020||
|357|[20](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1110s)|[00:18:30,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1110s)|00:18:30,700||
|358|[840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1110s)|[00:18:31,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1111s)|00:18:34,300||
|359|—|[00:18:34,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1114s)|00:18:36,540||
|360|[400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1116s)|[00:18:36,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1116s)|00:18:39,440||
|361|—|[00:18:39,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1119s)|00:18:42,480|●|
|362|—|[00:18:42,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1122s)|00:18:44,380||
|363|[420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1124s)|[00:18:44,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1124s)|00:18:48,000||
|364|—|[00:18:48,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1128s)|00:18:51,040||
|365|—|[00:18:51,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1131s)|00:18:52,640||
|366|—|[00:18:52,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1132s)|00:18:58,340||
|367|—|[00:18:58,340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1138s)|00:19:01,640||
|368|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1141s)|[00:19:01,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1141s)|00:19:03,820||
|369|—|[00:19:03,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1143s)|00:19:05,340||
|370|[860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1145s)|[00:19:06,200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1146s)|00:19:10,260||
|371|—|[00:19:10,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1150s)|00:19:13,200||
|372|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1153s)|[00:19:13,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1153s)|00:19:15,500|●|
|373|—|[00:19:15,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1155s)|00:19:18,700||
|374|—|[00:19:18,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1158s)|00:19:21,140||
|375|[1000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1161s)|[00:19:22,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1162s)|00:19:24,860||
|376|—|[00:19:24,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1164s)|00:19:30,140||
|377|—|[00:19:30,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1170s)|00:19:31,840||
|378|[1380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1171s)|[00:19:33,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1173s)|00:19:33,900||
|379|[240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1173s)|[00:19:34,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1174s)|00:19:39,360||
|380|—|[00:19:39,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1179s)|00:19:42,420||
|381|[960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1182s)|[00:19:43,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1183s)|00:19:44,280||
|382|[400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1184s)|[00:19:44,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1184s)|00:19:52,120||
|383|—|[00:19:52,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1192s)|00:19:55,440||
|384|—|[00:19:55,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1195s)|00:19:57,940||
|385|—|[00:19:57,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1197s)|00:20:01,160||
|386|[620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1201s)|[00:20:01,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1201s)|00:20:04,160||
|387|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1204s)|[00:20:04,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1204s)|00:20:07,220||
|388|—|[00:20:07,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1207s)|00:20:10,360|●|
|389|—|[00:20:10,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1210s)|00:20:13,520||
|390|—|[00:20:13,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1213s)|00:20:15,680||
|391|—|[00:20:15,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1215s)|00:20:19,480||
|392|—|[00:20:19,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1219s)|00:20:23,660||
|393|—|[00:20:23,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1223s)|00:20:25,540||
|394|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1225s)|[00:20:25,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1225s)|00:20:28,380||
|395|—|[00:20:28,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1228s)|00:20:30,080||
|396|[1060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1230s)|[00:20:31,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1231s)|00:20:34,980||
|397|—|[00:20:34,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1234s)|00:20:39,320||
|398|—|[00:20:39,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1239s)|00:20:43,260||
|399|—|[00:20:43,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1243s)|00:20:47,680||
|400|[820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1247s)|[00:20:48,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1248s)|00:20:52,660|●|

### 00:20:52 · [401–500](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L1601-L1999)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|401|—|[00:20:52,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1252s)|00:20:55,880||
|402|—|[00:20:55,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1255s)|00:20:56,280||
|403|[880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1256s)|[00:20:57,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1257s)|00:20:59,920||
|404|—|[00:20:59,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1259s)|00:21:02,960||
|405|—|[00:21:02,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1262s)|00:21:05,400||
|406|—|[00:21:05,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1265s)|00:21:07,900||
|407|—|[00:21:07,900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1267s)|00:21:10,820||
|408|—|[00:21:10,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1270s)|00:21:13,600||
|409|—|[00:21:13,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1273s)|00:21:16,400||
|410|—|[00:21:16,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1276s)|00:21:22,160||
|411|—|[00:21:22,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1282s)|00:21:27,580||
|412|—|[00:21:27,580](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1287s)|00:21:31,000||
|413|—|[00:21:31,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1291s)|00:21:31,100||
|414|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1291s)|[00:21:31,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1291s)|00:21:34,020||
|415|—|[00:21:34,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1294s)|00:21:36,220||
|416|[140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1296s)|[00:21:36,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1296s)|00:21:39,580|●|
|417|—|[00:21:39,580](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1299s)|00:21:40,040||
|418|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1300s)|[00:21:40,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1300s)|00:21:43,060||
|419|—|[00:21:43,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1303s)|00:21:46,940||
|420|[520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1306s)|[00:21:47,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1307s)|00:21:50,060||
|421|—|[00:21:50,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1310s)|00:21:52,580||
|422|—|[00:21:52,580](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1312s)|00:21:54,860||
|423|—|[00:21:54,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1314s)|00:21:59,800||
|424|[60](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1319s)|[00:21:59,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1319s)|00:22:02,500||
|425|—|[00:22:02,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1322s)|00:22:03,480||
|426|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1323s)|[00:22:03,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1323s)|00:22:05,560||
|427|[240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1325s)|[00:22:05,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1325s)|00:22:08,060||
|428|—|[00:22:08,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1328s)|00:22:11,240||
|429|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1331s)|[00:22:11,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1331s)|00:22:16,740||
|430|[260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1336s)|[00:22:17,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1337s)|00:22:20,800|●|
|431|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1340s)|[00:22:20,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1340s)|00:22:22,640|●|
|432|—|[00:22:22,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1342s)|00:22:27,120||
|433|—|[00:22:27,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1347s)|00:22:31,320||
|434|—|[00:22:31,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1351s)|00:22:32,920||
|435|[720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1352s)|[00:22:33,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1353s)|00:22:37,560||
|436|—|[00:22:37,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1357s)|00:22:41,540||
|437|—|[00:22:41,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1361s)|00:22:45,300||
|438|—|[00:22:45,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1365s)|00:22:48,420||
|439|[600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1368s)|[00:22:49,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1369s)|00:22:53,540||
|440|—|[00:22:53,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1373s)|00:22:53,880||
|441|[940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1373s)|[00:22:54,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1374s)|00:22:58,000||
|442|—|[00:22:58,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1378s)|00:23:01,600||
|443|—|[00:23:01,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1381s)|00:23:06,980|●|
|444|—|[00:23:06,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1386s)|00:23:13,420||
|445|—|[00:23:13,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1393s)|00:23:13,940||
|446|[700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1393s)|[00:23:14,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1394s)|00:23:18,500||
|447|—|[00:23:18,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1398s)|00:23:21,440||
|448|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1401s)|[00:23:21,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1401s)|00:23:23,500|●|
|449|—|[00:23:23,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1403s)|00:23:27,800||
|450|—|[00:23:27,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1407s)|00:23:31,620||
|451|—|[00:23:31,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1411s)|00:23:34,540|●|
|452|—|[00:23:34,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1414s)|00:23:37,700||
|453|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1417s)|[00:23:38,200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1418s)|00:23:39,220||
|454|[760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1419s)|[00:23:39,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1419s)|00:23:44,520||
|455|[1780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1424s)|[00:23:46,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1426s)|00:23:50,940||
|456|[400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1430s)|[00:23:51,340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1431s)|00:23:54,140||
|457|—|[00:23:54,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1434s)|00:24:01,300||
|458|—|[00:24:01,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1441s)|00:24:04,640||
|459|[140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1444s)|[00:24:04,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1444s)|00:24:08,180||
|460|—|[00:24:08,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1448s)|00:24:10,640||
|461|—|[00:24:10,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1450s)|00:24:13,620||
|462|—|[00:24:13,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1453s)|00:24:15,020||
|463|[1360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1455s)|[00:24:16,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1456s)|00:24:19,120|●|
|464|—|[00:24:19,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1459s)|00:24:20,020||
|465|[200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1460s)|[00:24:20,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1460s)|00:24:24,940||
|466|—|[00:24:24,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1464s)|00:24:29,440||
|467|—|[00:24:29,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1469s)|00:24:32,980||
|468|—|[00:24:32,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1472s)|00:24:36,240||
|469|—|[00:24:36,240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1476s)|00:24:38,500||
|470|—|[00:24:38,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1478s)|00:24:42,920||
|471|[880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1482s)|[00:24:43,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1483s)|00:24:46,860||
|472|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1486s)|[00:24:46,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1486s)|00:24:51,660||
|473|[420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1491s)|[00:24:52,080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1492s)|00:24:52,900||
|474|—|[00:24:52,900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1492s)|00:24:55,820||
|475|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1495s)|[00:24:55,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1495s)|00:24:58,600||
|476|—|[00:24:58,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1498s)|00:25:02,260||
|477|—|[00:25:02,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1502s)|00:25:04,460||
|478|—|[00:25:04,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1504s)|00:25:09,620||
|479|—|[00:25:09,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1509s)|00:25:12,680||
|480|—|[00:25:12,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1512s)|00:25:14,060||
|481|[200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1514s)|[00:25:14,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1514s)|00:25:15,020||
|482|[540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1515s)|[00:25:15,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1515s)|00:25:16,660||
|483|[440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1516s)|[00:25:17,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1517s)|00:25:23,780||
|484|[280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1523s)|[00:25:24,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1524s)|00:25:26,700||
|485|—|[00:25:26,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1526s)|00:25:29,860||
|486|—|[00:25:29,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1529s)|00:25:32,380||
|487|[840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1532s)|[00:25:33,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1533s)|00:25:34,240||
|488|[740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1534s)|[00:25:34,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1534s)|00:25:39,000||
|489|—|[00:25:39,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1539s)|00:25:41,120||
|490|—|[00:25:41,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1541s)|00:25:43,640||
|491|—|[00:25:43,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1543s)|00:25:48,180||
|492|—|[00:25:48,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1548s)|00:25:52,220||
|493|—|[00:25:52,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1552s)|00:25:54,100||
|494|[560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1554s)|[00:25:54,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1554s)|00:25:59,500|●|
|495|—|[00:25:59,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1559s)|00:26:03,680||
|496|[1200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1563s)|[00:26:04,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1564s)|00:26:07,520|●|
|497|[400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1567s)|[00:26:07,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1567s)|00:26:14,740||
|498|—|[00:26:14,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1574s)|00:26:18,660||
|499|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1578s)|[00:26:19,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1579s)|00:26:22,420|●|
|500|—|[00:26:22,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1582s)|00:26:27,800||

### 00:26:27 · [501–600](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L2001-L2399)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|501|—|[00:26:27,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1587s)|00:26:28,120||
|502|[740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1588s)|[00:26:28,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1588s)|00:26:31,120|●|
|503|—|[00:26:31,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1591s)|00:26:33,600||
|504|—|[00:26:33,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1593s)|00:26:37,980||
|505|—|[00:26:37,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1597s)|00:26:41,540||
|506|—|[00:26:41,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1601s)|00:26:43,700||
|507|—|[00:26:43,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1603s)|00:26:47,560||
|508|—|[00:26:47,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1607s)|00:26:50,940||
|509|—|[00:26:50,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1610s)|00:26:55,680||
|510|—|[00:26:55,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1615s)|00:26:58,560||
|511|—|[00:26:58,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1618s)|00:27:00,680||
|512|[40](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1620s)|[00:27:00,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1620s)|00:27:02,440||
|513|[680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1622s)|[00:27:03,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1623s)|00:27:08,760|●|
|514|—|[00:27:08,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1628s)|00:27:12,220||
|515|—|[00:27:12,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1632s)|00:27:15,200||
|516|—|[00:27:15,200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1635s)|00:27:18,660||
|517|—|[00:27:18,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1638s)|00:27:21,240||
|518|—|[00:27:21,240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1641s)|00:27:21,900||
|519|[560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1641s)|[00:27:22,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1642s)|00:27:26,900||
|520|[60](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1646s)|[00:27:26,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1646s)|00:27:29,740||
|521|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1649s)|[00:27:29,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1649s)|00:27:32,000||
|522|—|[00:27:32,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1652s)|00:27:34,980||
|523|[440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1654s)|[00:27:35,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1655s)|00:27:38,180||
|524|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1658s)|[00:27:38,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1658s)|00:27:40,280||
|525|—|[00:27:40,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1660s)|00:27:43,460||
|526|—|[00:27:43,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1663s)|00:27:46,600||
|527|—|[00:27:46,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1666s)|00:27:49,680||
|528|—|[00:27:49,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1669s)|00:27:54,380|●|
|529|—|[00:27:54,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1674s)|00:27:55,580||
|530|[480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1675s)|[00:27:56,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1676s)|00:27:59,600||
|531|—|[00:27:59,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1679s)|00:28:02,620||
|532|—|[00:28:02,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1682s)|00:28:02,880||
|533|[400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1682s)|[00:28:03,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1683s)|00:28:04,980||
|534|—|[00:28:04,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1684s)|00:28:08,280|●|
|535|—|[00:28:08,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1688s)|00:28:11,820||
|536|—|[00:28:11,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1691s)|00:28:13,180||
|537|—|[00:28:13,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1693s)|00:28:18,280||
|538|[820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1698s)|[00:28:19,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1699s)|00:28:22,660||
|539|—|[00:28:22,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1702s)|00:28:23,480||
|540|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1703s)|[00:28:23,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1703s)|00:28:27,940||
|541|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1707s)|[00:28:28,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1708s)|00:28:30,980||
|542|—|[00:28:30,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1710s)|00:28:32,660||
|543|[1100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1712s)|[00:28:33,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1713s)|00:28:36,080||
|544|—|[00:28:36,080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1716s)|00:28:41,800||
|545|—|[00:28:41,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1721s)|00:28:43,360||
|546|—|[00:28:43,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1723s)|00:28:46,240||
|547|[700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1726s)|[00:28:46,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1726s)|00:28:49,460||
|548|[780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1729s)|[00:28:50,240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1730s)|00:28:52,640||
|549|[380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1732s)|[00:28:53,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1733s)|00:28:57,000||
|550|—|[00:28:57,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1737s)|00:29:00,440||
|551|—|[00:29:00,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1740s)|00:29:01,300||
|552|[300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1741s)|[00:29:01,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1741s)|00:29:04,260||
|553|—|[00:29:04,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1744s)|00:29:07,300||
|554|—|[00:29:07,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1747s)|00:29:11,940||
|555|—|[00:29:11,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1751s)|00:29:13,440||
|556|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1753s)|[00:29:13,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1753s)|00:29:16,220||
|557|—|[00:29:16,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1756s)|00:29:20,700||
|558|[1020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1760s)|[00:29:21,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1761s)|00:29:25,500||
|559|—|[00:29:25,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1765s)|00:29:28,080||
|560|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1768s)|[00:29:28,200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1768s)|00:29:29,640||
|561|[780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1769s)|[00:29:30,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1770s)|00:29:34,080||
|562|—|[00:29:34,080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1774s)|00:29:38,980||
|563|—|[00:29:38,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1778s)|00:29:44,020||
|564|—|[00:29:44,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1784s)|00:29:47,300||
|565|—|[00:29:47,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1787s)|00:29:52,540||
|566|—|[00:29:52,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1792s)|00:29:56,700||
|567|—|[00:29:56,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1796s)|00:30:02,020||
|568|—|[00:30:02,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1802s)|00:30:03,100||
|569|—|[00:30:03,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1803s)|00:30:07,580||
|570|[340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1807s)|[00:30:07,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1807s)|00:30:10,380||
|571|[720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1810s)|[00:30:11,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1811s)|00:30:13,920||
|572|—|[00:30:13,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1813s)|00:30:21,100||
|573|—|[00:30:21,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1821s)|00:30:25,280||
|574|—|[00:30:25,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1825s)|00:30:28,840||
|575|—|[00:30:28,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1828s)|00:30:31,840||
|576|—|[00:30:31,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1831s)|00:30:38,620||
|577|—|[00:30:38,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1838s)|00:30:41,940||
|578|—|[00:30:41,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1841s)|00:30:42,400||
|579|[840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1842s)|[00:30:43,240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1843s)|00:30:45,860|●|
|580|[200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1845s)|[00:30:46,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1846s)|00:30:48,460||
|581|—|[00:30:48,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1848s)|00:30:54,040||
|582|—|[00:30:54,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1854s)|00:30:57,700||
|583|[1320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1857s)|[00:30:59,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1859s)|00:31:04,260||
|584|—|[00:31:04,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1864s)|00:31:08,400||
|585|—|[00:31:08,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1868s)|00:31:10,460||
|586|—|[00:31:10,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1870s)|00:31:11,880||
|587|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1871s)|[00:31:12,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1872s)|00:31:14,360||
|588|—|[00:31:14,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1874s)|00:31:16,120||
|589|—|[00:31:16,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1876s)|00:31:20,840||
|590|—|[00:31:20,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1880s)|00:31:21,500||
|591|[140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1881s)|[00:31:21,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1881s)|00:31:23,700||
|592|—|[00:31:23,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1883s)|00:31:24,380||
|593|[960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1884s)|[00:31:25,340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1885s)|00:31:27,800||
|594|—|[00:31:27,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1887s)|00:31:30,000|●|
|595|—|[00:31:30,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1890s)|00:31:32,000|●|
|596|—|[00:31:32,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1892s)|00:31:32,580||
|597|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1892s)|[00:31:32,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1892s)|00:31:35,220||
|598|—|[00:31:35,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1895s)|00:31:36,040||
|599|[1840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1896s)|[00:31:37,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1897s)|00:31:41,080||
|600|—|[00:31:41,080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1901s)|00:31:44,140||

### 00:31:44 · [601–700](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L2401-L2799)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|601|—|[00:31:44,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1904s)|00:31:48,180||
|602|—|[00:31:48,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1908s)|00:31:50,280||
|603|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1910s)|[00:31:50,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1910s)|00:31:53,760||
|604|—|[00:31:53,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1913s)|00:31:57,460||
|605|[880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1917s)|[00:31:58,340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1918s)|00:31:58,840|●|
|606|[420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1918s)|[00:31:59,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1919s)|00:32:01,320|●|
|607|[2000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1921s)|[00:32:03,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1923s)|00:32:04,300||
|608|[1860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1924s)|[00:32:06,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1926s)|00:32:07,600||
|609|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1927s)|[00:32:07,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1927s)|00:32:10,480||
|610|[3200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1930s)|[00:32:13,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1933s)|00:32:16,280||
|611|[480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1936s)|[00:32:16,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1936s)|00:32:18,360||
|612|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1938s)|[00:32:18,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1938s)|00:32:21,360||
|613|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1941s)|[00:32:21,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1941s)|00:32:26,280||
|614|—|[00:32:26,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1946s)|00:32:28,520||
|615|[1840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1948s)|[00:32:30,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1950s)|00:32:32,860|●|
|616|[320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1952s)|[00:32:33,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1953s)|00:32:36,280||
|617|—|[00:32:36,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1956s)|00:32:38,180||
|618|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1958s)|[00:32:38,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1958s)|00:32:41,860||
|619|—|[00:32:41,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1961s)|00:32:44,980||
|620|[920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1964s)|[00:32:45,900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1965s)|00:32:49,820||
|621|—|[00:32:49,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1969s)|00:32:50,460||
|622|[540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1970s)|[00:32:51,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1971s)|00:32:55,780||
|623|—|[00:32:55,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1975s)|00:32:58,740||
|624|—|[00:32:58,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1978s)|00:33:02,640||
|625|[220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1982s)|[00:33:02,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1982s)|00:33:04,400||
|626|—|[00:33:04,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1984s)|00:33:04,660||
|627|[220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1984s)|[00:33:04,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1984s)|00:33:06,840||
|628|[220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1986s)|[00:33:07,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1987s)|00:33:08,820||
|629|[440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1988s)|[00:33:09,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1989s)|00:33:12,060|●|
|630|—|[00:33:12,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1992s)|00:33:12,860||
|631|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1992s)|[00:33:12,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1992s)|00:33:15,240||
|632|—|[00:33:15,240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1995s)|00:33:16,360||
|633|[760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1996s)|[00:33:17,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=1997s)|00:33:20,960||
|634|—|[00:33:20,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2000s)|00:33:22,040||
|635|[10720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2002s)|[00:33:32,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2012s)|00:33:35,220||
|636|—|[00:33:35,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2015s)|00:33:37,600||
|637|[980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2017s)|[00:33:38,580](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2018s)|00:33:41,080||
|638|—|[00:33:41,080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2021s)|00:33:44,180||
|639|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2024s)|[00:33:44,340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2024s)|00:33:45,160||
|640|[360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2025s)|[00:33:45,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2025s)|00:33:47,320||
|641|[1160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2027s)|[00:33:48,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2028s)|00:33:51,840|●|
|642|—|[00:33:51,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2031s)|00:33:55,620||
|643|—|[00:33:55,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2035s)|00:33:56,880||
|644|—|[00:33:56,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2036s)|00:34:03,140||
|645|—|[00:34:03,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2043s)|00:34:07,320||
|646|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2047s)|[00:34:07,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2047s)|00:34:09,719||
|647|[101](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2049s)|[00:34:09,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2049s)|00:34:10,500||
|648|[300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2050s)|[00:34:10,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2050s)|00:34:13,820||
|649|[560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2053s)|[00:34:14,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2054s)|00:34:16,639||
|650|[721](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2056s)|[00:34:17,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2057s)|00:34:21,320||
|651|—|[00:34:21,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2061s)|00:34:25,400||
|652|—|[00:34:25,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2065s)|00:34:29,420||
|653|[440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2069s)|[00:34:29,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2069s)|00:34:32,360||
|654|—|[00:34:32,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2072s)|00:34:34,719|●|
|655|[201](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2074s)|[00:34:34,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2074s)|00:34:39,080||
|656|[440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2079s)|[00:34:39,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2079s)|00:34:41,040||
|657|[1040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2081s)|[00:34:42,080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2082s)|00:34:44,940||
|658|—|[00:34:44,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2084s)|00:34:48,199||
|659|—|[00:34:48,199](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2088s)|00:34:49,480||
|660|[159](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2089s)|[00:34:49,639](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2089s)|00:34:51,460||
|661|—|[00:34:51,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2091s)|00:34:53,960||
|662|—|[00:34:53,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2093s)|00:34:55,840||
|663|[580](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2095s)|[00:34:56,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2096s)|00:34:58,940||
|664|—|[00:34:58,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2098s)|00:35:00,520||
|665|[520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2100s)|[00:35:01,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2101s)|00:35:02,520|●|
|666|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2102s)|[00:35:02,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2102s)|00:35:04,420||
|667|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2104s)|[00:35:04,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2104s)|00:35:07,200||
|668|—|[00:35:07,200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2107s)|00:35:07,740||
|669|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2107s)|[00:35:08,240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2108s)|00:35:10,300||
|670|—|[00:35:10,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2110s)|00:35:14,500||
|671|—|[00:35:14,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2114s)|00:35:17,720||
|672|—|[00:35:17,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2117s)|00:35:19,520||
|673|[300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2119s)|[00:35:19,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2119s)|00:35:24,900||
|674|—|[00:35:24,900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2124s)|00:35:27,360||
|675|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2127s)|[00:35:27,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2127s)|00:35:28,080||
|676|[640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2128s)|[00:35:28,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2128s)|00:35:31,440|●|
|677|—|[00:35:31,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2131s)|00:35:33,160|●|
|678|[320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2133s)|[00:35:33,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2133s)|00:35:35,220||
|679|[560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2135s)|[00:35:35,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2135s)|00:35:40,660||
|680|—|[00:35:40,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2140s)|00:35:47,280||
|681|[280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2147s)|[00:35:47,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2147s)|00:35:52,120||
|682|—|[00:35:52,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2152s)|00:35:53,840||
|683|[3310](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2153s)|[00:35:57,150](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2157s)|00:36:00,130||
|684|—|[00:36:00,130](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2160s)|00:36:00,550||
|685|[960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2160s)|[00:36:01,510](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2161s)|00:36:04,190||
|686|—|[00:36:04,190](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2164s)|00:36:08,150||
|687|[1200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2168s)|[00:36:09,350](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2169s)|00:36:12,890||
|688|—|[00:36:12,890](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2172s)|00:36:18,290||
|689|[40](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2178s)|[00:36:18,330](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2178s)|00:36:20,450||
|690|[3910](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2180s)|[00:36:24,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2184s)|00:36:24,750||
|691|[3810](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2184s)|[00:36:28,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2188s)|00:36:29,980|●|
|692|[1140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2189s)|[00:36:31,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2191s)|00:36:32,160||
|693|[1100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2192s)|[00:36:33,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2193s)|00:36:39,760||
|694|—|[00:36:39,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2199s)|00:36:41,760||
|695|[880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2201s)|[00:36:42,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2202s)|00:36:45,620||
|696|—|[00:36:45,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2205s)|00:36:47,460||
|697|—|[00:36:47,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2207s)|00:36:48,260||
|698|[780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2208s)|[00:36:49,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2209s)|00:36:53,000||
|699|—|[00:36:53,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2213s)|00:36:56,520|●|
|700|[740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2216s)|[00:36:57,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2217s)|00:36:59,920||

### 00:37:00 · [701–800](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L2801-L3199)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|701|[620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2219s)|[00:37:00,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2220s)|00:37:02,480||
|702|[200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2222s)|[00:37:02,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2222s)|00:37:06,860|●|
|703|[460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2226s)|[00:37:07,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2227s)|00:37:09,060||
|704|[120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2229s)|[00:37:09,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2229s)|00:37:11,400||
|705|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2231s)|[00:37:11,500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2231s)|00:37:15,400||
|706|—|[00:37:15,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2235s)|00:37:16,420||
|707|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2236s)|[00:37:16,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2236s)|00:37:21,380||
|708|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2241s)|[00:37:21,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2241s)|00:37:25,140||
|709|—|[00:37:25,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2245s)|00:37:27,900||
|710|—|[00:37:27,900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2247s)|00:37:29,680||
|711|[340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2249s)|[00:37:30,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2250s)|00:37:34,760||
|712|—|[00:37:34,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2254s)|00:37:38,400||
|713|—|[00:37:38,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2258s)|00:37:42,260||
|714|—|[00:37:42,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2262s)|00:37:43,840||
|715|—|[00:37:43,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2263s)|00:37:47,880||
|716|—|[00:37:47,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2267s)|00:37:54,040||
|717|—|[00:37:54,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2274s)|00:37:58,020||
|718|[540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2278s)|[00:37:58,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2278s)|00:37:59,680||
|719|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2279s)|[00:37:59,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2279s)|00:38:01,780||
|720|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2281s)|[00:38:01,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2281s)|00:38:04,140||
|721|[5850](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2284s)|[00:38:09,990](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2289s)|00:38:14,830||
|722|[2060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2294s)|[00:38:16,890](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2296s)|00:38:20,670||
|723|—|[00:38:20,670](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2300s)|00:38:25,210||
|724|—|[00:38:25,210](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2305s)|00:38:26,170||
|725|[820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2306s)|[00:38:26,990](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2306s)|00:38:29,030||
|726|[140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2309s)|[00:38:29,170](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2309s)|00:38:31,510||
|727|—|[00:38:31,510](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2311s)|00:38:31,810||
|728|[140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2311s)|[00:38:31,950](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2311s)|00:38:33,210||
|729|[440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2313s)|[00:38:33,650](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2313s)|00:38:34,270||
|730|[520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2314s)|[00:38:34,790](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2314s)|00:38:37,970||
|731|—|[00:38:37,970](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2317s)|00:38:41,770||
|732|—|[00:38:41,770](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2321s)|00:38:43,090||
|733|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2323s)|[00:38:43,190](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2323s)|00:38:48,030||
|734|—|[00:38:48,030](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2328s)|00:38:52,230||
|735|—|[00:38:52,230](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2332s)|00:38:54,010|●|
|736|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2334s)|[00:38:54,090](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2334s)|00:38:56,570||
|737|—|[00:38:56,570](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2336s)|00:39:00,910||
|738|—|[00:39:00,910](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2340s)|00:39:02,090||
|739|[480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2342s)|[00:39:02,570](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2342s)|00:39:02,790||
|740|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2342s)|[00:39:02,950](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2342s)|00:39:07,050||
|741|—|[00:39:07,050](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2347s)|00:39:10,630||
|742|—|[00:39:10,630](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2350s)|00:39:12,210||
|743|[640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2352s)|[00:39:12,850](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2352s)|00:39:13,910|●|
|744|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2353s)|[00:39:14,410](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2354s)|00:39:16,390||
|745|[3740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2356s)|[00:39:20,130](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2360s)|00:39:23,550|●|
|746|[1480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2363s)|[00:39:25,030](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2365s)|00:39:28,090||
|747|—|[00:39:28,090](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2368s)|00:39:31,610||
|748|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2371s)|[00:39:31,710](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2371s)|00:39:32,210||
|749|[720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2372s)|[00:39:32,930](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2372s)|00:39:34,350|●|
|750|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2374s)|[00:39:34,450](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2374s)|00:39:36,710|●|
|751|[1220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2376s)|[00:39:37,930](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2377s)|00:39:41,690||
|752|[1180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2381s)|[00:39:42,870](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2382s)|00:39:44,610||
|753|[1020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2384s)|[00:39:45,630](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2385s)|00:39:48,170||
|754|[220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2388s)|[00:39:48,390](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2388s)|00:39:51,950|●|
|755|[680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2391s)|[00:39:52,630](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2392s)|00:39:53,770||
|756|[540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2393s)|[00:39:54,310](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2394s)|00:39:57,070|●|
|757|[480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2397s)|[00:39:57,550](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2397s)|00:40:02,150|●|
|758|[700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2402s)|[00:40:02,850](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2402s)|00:40:05,210||
|759|—|[00:40:05,210](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2405s)|00:40:07,750||
|760|—|[00:40:07,750](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2407s)|00:40:09,510||
|761|[1260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2409s)|[00:40:10,770](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2410s)|00:40:12,030|●|
|762|—|[00:40:12,030](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2412s)|00:40:15,250||
|763|—|[00:40:15,250](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2415s)|00:40:19,510||
|764|—|[00:40:19,510](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2419s)|00:40:21,190||
|765|[760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2421s)|[00:40:21,950](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2421s)|00:40:23,870|●|
|766|[1200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2423s)|[00:40:25,070](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2425s)|00:40:25,530||
|767|[360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2425s)|[00:40:25,890](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2425s)|00:40:27,970|●|
|768|[360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2427s)|[00:40:28,330](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2428s)|00:40:32,870||
|769|—|[00:40:32,870](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2432s)|00:40:35,790||
|770|—|[00:40:35,790](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2435s)|00:40:36,170||
|771|[260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2436s)|[00:40:36,430](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2436s)|00:40:37,830||
|772|[5860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2437s)|[00:40:43,690](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2443s)|00:40:47,840|●|
|773|[3420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2447s)|[00:40:51,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2451s)|00:40:54,880||
|774|—|[00:40:54,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2454s)|00:40:55,800||
|775|[920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2455s)|[00:40:56,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2456s)|00:41:03,580|●|
|776|—|[00:41:03,580](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2463s)|00:41:04,120||
|777|[880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2464s)|[00:41:05,000](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2465s)|00:41:07,380||
|778|—|[00:41:07,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2467s)|00:41:11,940||
|779|—|[00:41:11,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2471s)|00:41:15,960||
|780|—|[00:41:15,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2475s)|00:41:21,160||
|781|—|[00:41:21,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2481s)|00:41:22,360||
|782|[620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2482s)|[00:41:22,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2482s)|00:41:27,260|●|
|783|—|[00:41:27,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2487s)|00:41:30,840||
|784|—|[00:41:30,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2490s)|00:41:33,280||
|785|—|[00:41:33,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2493s)|00:41:35,760||
|786|—|[00:41:35,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2495s)|00:41:39,580||
|787|—|[00:41:39,580](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2499s)|00:41:44,100||
|788|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2504s)|[00:41:44,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2504s)|00:41:46,100||
|789|—|[00:41:46,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2506s)|00:41:50,400||
|790|—|[00:41:50,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2510s)|00:41:51,880||
|791|[240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2511s)|[00:41:52,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2512s)|00:41:53,880||
|792|[60](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2513s)|[00:41:53,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2513s)|00:41:55,480||
|793|[1660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2515s)|[00:41:57,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2517s)|00:42:01,320||
|794|[940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2521s)|[00:42:02,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2522s)|00:42:05,180||
|795|[760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2525s)|[00:42:05,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2525s)|00:42:08,100||
|796|—|[00:42:08,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2528s)|00:42:11,300||
|797|—|[00:42:11,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2531s)|00:42:12,660||
|798|[220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2532s)|[00:42:12,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2532s)|00:42:15,860||
|799|—|[00:42:15,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2535s)|00:42:18,100||
|800|—|[00:42:18,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2538s)|00:42:20,240||

### 00:42:21 · [801–900](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L3201-L3599)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|801|[980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2540s)|[00:42:21,220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2541s)|00:42:23,960||
|802|[740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2543s)|[00:42:24,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2544s)|00:42:28,320||
|803|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2548s)|[00:42:28,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2548s)|00:42:31,300||
|804|—|[00:42:31,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2551s)|00:42:31,660||
|805|[1700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2551s)|[00:42:33,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2553s)|00:42:38,020||
|806|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2558s)|[00:42:38,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2558s)|00:42:38,800||
|807|[1280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2558s)|[00:42:40,080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2560s)|00:42:44,280||
|808|—|[00:42:44,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2564s)|00:42:47,840||
|809|—|[00:42:47,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2567s)|00:42:50,760||
|810|—|[00:42:50,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2570s)|00:42:54,180||
|811|—|[00:42:54,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2574s)|00:42:54,840||
|812|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2574s)|[00:42:54,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2574s)|00:42:57,040||
|813|[980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2577s)|[00:42:58,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2578s)|00:42:59,840||
|814|—|[00:42:59,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2579s)|00:43:02,840|●|
|815|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2582s)|[00:43:03,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2583s)|00:43:05,260||
|816|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2585s)|[00:43:05,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2585s)|00:43:08,740||
|817|—|[00:43:08,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2588s)|00:43:12,340||
|818|[920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2592s)|[00:43:13,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2593s)|00:43:15,160||
|819|[500](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2595s)|[00:43:15,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2595s)|00:43:18,420||
|820|—|[00:43:18,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2598s)|00:43:20,680||
|821|—|[00:43:20,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2600s)|00:43:21,460||
|822|[220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2601s)|[00:43:21,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2601s)|00:43:24,560||
|823|—|[00:43:24,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2604s)|00:43:26,740||
|824|—|[00:43:26,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2606s)|00:43:27,360||
|825|—|[00:43:27,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2607s)|00:43:30,880||
|826|—|[00:43:30,880](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2610s)|00:43:33,560||
|827|[1220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2613s)|[00:43:34,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2614s)|00:43:37,120||
|828|[640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2617s)|[00:43:37,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2617s)|00:43:39,760||
|829|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2619s)|[00:43:39,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2619s)|00:43:41,600||
|830|[1300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2621s)|[00:43:42,900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2622s)|00:43:46,400||
|831|[260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2626s)|[00:43:46,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2626s)|00:43:47,660||
|832|[1100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2627s)|[00:43:48,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2628s)|00:43:51,420||
|833|—|[00:43:51,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2631s)|00:43:54,760||
|834|—|[00:43:54,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2634s)|00:43:59,080||
|835|[660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2639s)|[00:43:59,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2639s)|00:44:02,260|●|
|836|[220](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2642s)|[00:44:02,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2642s)|00:44:03,920||
|837|[780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2643s)|[00:44:04,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2644s)|00:44:09,040||
|838|—|[00:44:09,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2649s)|00:44:11,960||
|839|—|[00:44:11,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2651s)|00:44:14,240|●|
|840|—|[00:44:14,240](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2654s)|00:44:18,720||
|841|[2740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2658s)|[00:44:21,460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2661s)|00:44:23,980||
|842|[1400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2663s)|[00:44:25,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2665s)|00:44:29,760|●|
|843|[800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2669s)|[00:44:30,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2670s)|00:44:34,100||
|844|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2674s)|[00:44:34,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2674s)|00:44:35,920||
|845|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2675s)|[00:44:36,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2676s)|00:44:38,560||
|846|—|[00:44:38,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2678s)|00:44:41,120||
|847|—|[00:44:41,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2681s)|00:44:41,460||
|848|[340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2681s)|[00:44:41,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2681s)|00:44:43,960||
|849|—|[00:44:43,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2683s)|00:44:46,520||
|850|—|[00:44:46,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2686s)|00:44:46,960||
|851|[750](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2686s)|[00:44:47,710](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2687s)|00:44:51,480||
|852|—|[00:44:51,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2691s)|00:44:52,740||
|853|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2692s)|[00:44:52,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2692s)|00:44:55,560||
|854|[560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2695s)|[00:44:56,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2696s)|00:45:02,320|●|
|855|—|[00:45:02,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2702s)|00:45:06,800||
|856|—|[00:45:06,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2706s)|00:45:07,820||
|857|[780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2707s)|[00:45:08,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2708s)|00:45:12,320||
|858|—|[00:45:12,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2712s)|00:45:15,880||
|859|[740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2715s)|[00:45:16,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2716s)|00:45:18,960||
|860|—|[00:45:18,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2718s)|00:45:22,840||
|861|—|[00:45:22,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2722s)|00:45:23,360||
|862|[480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2723s)|[00:45:23,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2723s)|00:45:26,060||
|863|—|[00:45:26,060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2726s)|00:45:27,060||
|864|[620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2727s)|[00:45:27,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2727s)|00:45:31,560||
|865|—|[00:45:31,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2731s)|00:45:33,500||
|866|[900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2733s)|[00:45:34,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2734s)|00:45:36,620||
|867|—|[00:45:36,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2736s)|00:45:38,060||
|868|[860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2738s)|[00:45:38,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2738s)|00:45:40,520||
|869|[260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2740s)|[00:45:40,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2740s)|00:45:43,160||
|870|—|[00:45:43,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2743s)|00:45:46,700|●|
|871|—|[00:45:46,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2746s)|00:45:47,400||
|872|[140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2747s)|[00:45:47,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2747s)|00:45:50,360||
|873|[680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2750s)|[00:45:51,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2751s)|00:45:56,700||
|874|—|[00:45:56,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2756s)|00:45:57,860||
|875|[620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2757s)|[00:45:58,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2758s)|00:45:59,840||
|876|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2759s)|[00:45:59,920](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2759s)|00:46:01,700||
|877|[420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2761s)|[00:46:02,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2762s)|00:46:03,460||
|878|[400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2763s)|[00:46:03,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2763s)|00:46:05,240||
|879|[200](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2765s)|[00:46:05,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2765s)|00:46:08,080||
|880|—|[00:46:08,080](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2768s)|00:46:10,400||
|881|—|[00:46:10,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2770s)|00:46:10,800||
|882|[720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2770s)|[00:46:11,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2771s)|00:46:11,740||
|883|—|[00:46:11,740](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2771s)|00:46:14,180||
|884|—|[00:46:14,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2774s)|00:46:16,700||
|885|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2776s)|[00:46:16,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2776s)|00:46:19,340||
|886|—|[00:46:19,340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2779s)|00:46:21,000||
|887|[1120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2781s)|[00:46:22,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2782s)|00:46:24,720||
|888|—|[00:46:24,720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2784s)|00:46:25,100||
|889|[540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2785s)|[00:46:25,640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2785s)|00:46:27,660||
|890|—|[00:46:27,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2787s)|00:46:29,140||
|891|[640](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2789s)|[00:46:29,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2789s)|00:46:31,780||
|892|—|[00:46:31,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2791s)|00:46:33,740||
|893|[1120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2793s)|[00:46:34,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2794s)|00:46:38,540||
|894|—|[00:46:38,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2798s)|00:46:43,600||
|895|—|[00:46:43,600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2803s)|00:46:47,040|●|
|896|—|[00:46:47,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2807s)|00:46:48,280||
|897|[40](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2808s)|[00:46:48,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2808s)|00:46:50,580||
|898|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2810s)|[00:46:50,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2810s)|00:46:53,980||
|899|—|[00:46:53,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2813s)|00:46:55,680||
|900|[160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2815s)|[00:46:55,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2815s)|00:47:00,620||

### 00:47:00 · [901–961](../../../курс-транскрипции/10.1%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L3601-L3843)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|901|—|[00:47:00,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2820s)|00:47:06,540||
|902|—|[00:47:06,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2826s)|00:47:10,300||
|903|[140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2830s)|[00:47:10,440](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2830s)|00:47:12,540||
|904|—|[00:47:12,540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2832s)|00:47:16,180||
|905|—|[00:47:16,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2836s)|00:47:19,700||
|906|[600](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2839s)|[00:47:20,300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2840s)|00:47:22,140||
|907|—|[00:47:22,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2842s)|00:47:24,580||
|908|[1100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2844s)|[00:47:25,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2845s)|00:47:28,560||
|909|—|[00:47:28,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2848s)|00:47:30,120||
|910|—|[00:47:30,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2850s)|00:47:31,680|●|
|911|[340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2851s)|[00:47:32,020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2852s)|00:47:34,360||
|912|—|[00:47:34,360](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2854s)|00:47:36,320||
|913|[860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2856s)|[00:47:37,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2857s)|00:47:41,240||
|914|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2861s)|[00:47:41,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2861s)|00:47:44,480||
|915|—|[00:47:44,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2864s)|00:47:46,780||
|916|—|[00:47:46,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2866s)|00:47:50,480||
|917|—|[00:47:50,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2870s)|00:47:54,840||
|918|[3020](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2874s)|[00:47:57,860](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2877s)|00:48:00,900||
|919|—|[00:48:00,900](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2880s)|00:48:05,480||
|920|—|[00:48:05,480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2885s)|00:48:07,260||
|921|—|[00:48:07,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2887s)|00:48:09,660|●|
|922|—|[00:48:09,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2889s)|00:48:11,820||
|923|[960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2891s)|[00:48:12,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2892s)|00:48:16,940||
|924|—|[00:48:16,940](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2896s)|00:48:19,180||
|925|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2899s)|[00:48:19,260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2899s)|00:48:20,700||
|926|[480](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2900s)|[00:48:21,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2901s)|00:48:22,160||
|927|—|[00:48:22,160](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2902s)|00:48:25,960||
|928|—|[00:48:25,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2905s)|00:48:27,980||
|929|—|[00:48:27,980](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2907s)|00:48:28,880||
|930|[80](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2908s)|[00:48:28,960](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2908s)|00:48:30,700||
|931|—|[00:48:30,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2910s)|00:48:33,280||
|932|—|[00:48:33,280](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2913s)|00:48:35,680||
|933|—|[00:48:35,680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2915s)|00:48:38,320||
|934|—|[00:48:38,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2918s)|00:48:39,060||
|935|[560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2919s)|[00:48:39,620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2919s)|00:48:42,700||
|936|[680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2922s)|[00:48:43,380](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2923s)|00:48:45,040||
|937|—|[00:48:45,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2925s)|00:48:45,900||
|938|[6760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2925s)|[00:48:52,660](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2932s)|00:48:55,140||
|939|—|[00:48:55,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2935s)|00:48:58,000||
|940|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2938s)|[00:48:58,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2938s)|00:49:00,080||
|941|[680](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2940s)|[00:49:00,760](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2940s)|00:49:02,860||
|942|[180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2942s)|[00:49:03,040](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2943s)|00:49:05,520|●|
|943|—|[00:49:05,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2945s)|00:49:05,920||
|944|[400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2945s)|[00:49:06,320](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2946s)|00:49:08,300|●|
|945|[540](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2948s)|[00:49:08,840](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2948s)|00:49:09,540||
|946|[260](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2949s)|[00:49:09,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2949s)|00:49:11,460||
|947|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2951s)|[00:49:11,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2951s)|00:49:12,700||
|948|[720](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2952s)|[00:49:13,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2953s)|00:49:16,820||
|949|—|[00:49:16,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2956s)|00:49:19,780|●|
|950|—|[00:49:19,780](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2959s)|00:49:20,100||
|951|[1300](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2960s)|[00:49:21,400](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2961s)|00:49:24,560|●|
|952|—|[00:49:24,560](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2964s)|00:49:24,960||
|953|[460](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2964s)|[00:49:25,420](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2965s)|00:49:28,080||
|954|[100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2968s)|[00:49:28,180](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2968s)|00:49:29,520|●|
|955|—|[00:49:29,520](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2969s)|00:49:34,820||
|956|—|[00:49:34,820](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2974s)|00:49:36,460||
|957|[340](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2976s)|[00:49:36,800](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2976s)|00:49:39,100||
|958|—|[00:49:39,100](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2979s)|00:49:41,700||
|959|—|[00:49:41,700](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2981s)|00:49:42,060||
|960|[1060](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2982s)|[00:49:43,120](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2983s)|00:49:43,520|●|
|961|[3620](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2983s)|[00:49:47,140](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2987s)|00:49:49,640||


## R44 · 27.12.2026 · письменный модуль 11

[Обратная сверка](../обучение-енота/Хомяк-навыки.md#r44--обратная-сверка-л8-и-10111): один MD целиком, 0 PNG, ранее SM3-10-R/PATH — те же 40/10/50 и +70R gross. Самостоятельно проверено отличие базы: 50 потерь по 1% исходного капитала — 50%; при 50 последовательных потерях по 1% текущего остаётся 0,99^50≈60,50% до расходов. Это условная арифметика, не реальные 100 исполнений; нулевой R не гарантирует нулевой чистый результат. [Парный итог](../../../обсуждения/обучение/HM-W11-итог.md) также выделяет порядок, неисполненные заявки, эффективное число зависимых наблюдений и подгонку. Сто случаев — ориентир, не достаточность; не считать уже раскрытые примеры независимым тестом. Не запускать. Л10.1/10.2 и TSV 14-го ещё ждут подробного прохода K02, нового A/V нет.

## R45 · 27.12.2026 · 12.1–12.4 и связь с Л9

[Полный проход письменных 12.1–12.7](../обучение-енота/Хомяк-навыки.md#r45--обратная-сверка-л9-и-121127) с семью PNG. Повторно установлены ветви 12.2/3: Frankfurt может только подвести или снять, NY может продолжить либо развернуть; 12.3·1 возврат выше ASL уже внутри Frankfurt, London не достигает ASH, NY проходит, отступает ниже и снова выше. Никакого подтверждения точных часов/приказов по схеме. 12.1 и 12.4 несовместимы без разграничения полного/рабочего окна и UTC+2/+3, SM3-10-ASIA прежний, не новое предупреждение. [HM-W122](../../../обсуждения/обучение/HM-W122-итог.md) после собственного чтения. Л9 №507–573 и №1087–1130 подтверждают разграничение учебного примера +70R и ускоренного replay; это не новый статистический случай, SM3-10-PATH сохраняется. Л10.1 SRT/TXT и JPG в R45 подробно ещё не перечитаны, точка №1/961.

## R46 · 27.12.2026 · продолжение SM3-10-SMT и SET

[Сквозная привязка](../обучение-енота/Хомяк-10.1-реплики.md), 961 реплика и 1 JPG. Для HM-L18 у отсутствующего у второго графика прохода теперь две отдельные причины. Наблюдаемый ряд не пересёк свой уровень либо на момент первого события обновление ещё не поступило. Одинаковый рисунок в конце дня не позволяет их различить. До проверки нужны фактические времена поступления обоих рядов, привязка экстремумов до события и указание знака связи. Для HM-A05 в пересекающихся сессиях разрешить несколько описательных меток одному ID, в общем знаменателе один вклад. Это уточнение прежнего примера. [K98](../Контроль.md) не предъявлялся.
