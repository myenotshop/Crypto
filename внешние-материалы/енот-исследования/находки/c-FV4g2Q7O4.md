# 10.2 Лекція BACKTESTING, РИНОК FOREX, PROP TRADING · сверка

**Срочно для штаба** · SM3-10-EXIT · 25.12.2026. [37:29–37:45](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2249s) не использовать как равенство исполнений. В рассмотренном ниже спотовом варианте отмена парной защиты возможна ещё до исполнения лимитной цели. Восстановить независимо остаток и защиту. Применение в системе не проверено.

SM3-10-GER · 03.05 и 08.01. [16:58–17:33](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1018s) — рассказ о вчерашнем GER40. Упоминание приватной группы не подтверждает публикацию до события. Лектор указывает четырёхчасовой FVG и Лондон. [17:40–18:22](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1060s) — окно 10–12, ближе к его концу упоминает 11:30 и 11:45, поглощение и отсутствие ожидания дополнительного подтверждения. Часовой пояс и точный бар по речи не определяются. На 17:57 и 18:17 видна смена разметки. Без журнала заявок исполнение не установлено. Это разбор с известным исходом.

**Гипотеза.** До события нужны инструмент, календарь сессии с учётом смены времени, существующий до реакции H4 FVG, определение поглощения и срок действия. На одних событиях отдельно изучить эффект окна и добавочного подтверждения. Контрпример — поглощение завершено уже после окна. При неизвестном часовом поясе не ставить метку допуска. Считать и пропущенные движения, отклонить фильтр при отсутствии устойчивого улучшения после издержек. Не переносить часы на крипту по аналогии.

[18:29–18:37](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1109s) — упомянуты будущие стримы. SRT заканчивается прощанием в 47:06. В [старом отчёте](../../../разборы-людочки/сверка-экрана-и-звука.md) есть хвост до 56:18,78. Доказательства совпадения версий и проверки этого хвоста в текущем проходе нет.

[Видео](https://www.youtube.com/watch?v=c-FV4g2Q7O4) · [SRT](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt) · [реестр](../Реестр.md) · [журнал](../Ревизия.md). Курс Хомяка, 24.12.2026 — дата сверки. Дата записи не установлена. После 00:47:06,170 фактическую длину остатка проверить в плеере.

## R10 · SM3-10-CLOCK · 11.05, 02.03 · 24.12.2026

Сверены Git blob и нижние области 41 JPG основного набора. В пяти найдены читаемые пары показаний проигрывателя в одинаковом месте. Часы торгового терминала не заменяют время воспроизведения. Ссылки на четыре кадра этой части в таблице наблюдений ниже.

| Лекция | Имя файла | Внутри кадра | Осталось | Экран минус имя |
|---|---|---|---|---:|
| [10.1](7KOzQnpRftg.md) | 28:42 | 28:43 | 21:11 | +1 с |
| 10.2 | 00:30 | 00:26 | 46:38 | −4 с |
| 10.2 | 09:57 | 09:54 | 37:10 | −3 с |
| 10.2 | 17:57 | 17:54 | 29:10 | −3 с |
| 10.2 | 18:17 | 18:14 | 28:50 | −3 с |

У четырёх кадров 10.2 сумма показаний 47:04, последняя отметка SRT 47:06,170. Прежнее упоминание 56:18,78 остаётся вопросом о версии. Это не доказывает, что потеряны девять минут или слова сдвинуты ровно на три секунды. Хранить отдельно версию, время файла, видимый счётчик, SRT и фактический момент смены экрана. Сверять по разным событиям в начале, середине, конце и после пауз. При несовпадении объектов между возможными привязками оставить связь неизвестной. По остальным 36 JPG смещение не оценено.

### SM3-10-NYM · 03.05, 03.06

В [00:14–00:29](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=14s) автор говорит об украинском времени. На JPG 00:30 видны EURUSD, 5m, Frankfurt 09:00–10:00, внизу графика UTC+2. Часовой пояс индикатора отдельно не виден. [12.4](../../../учебная-база/уроки/12.4.md) указывает UTC+3 и другое начало Нью-Йорка, чем 12.1. В [10.1, 46:34–47:06](https://www.youtube.com/watch?v=7KOzQnpRftg&t=2794s) автор различает подготовительный час и открытие фондового рынка. [Открытие основной сессии NYSE](https://www.nyse.com/trade/hours-calendars) и начало календарных суток из [12.5](../../../учебная-база/уроки/12.5.md) — разные события.

Проверено преобразование полуночи America/New_York в Europe/Kyiv по базе часовых поясов 2026c. Для 16 февраля, 16 апреля и 16 ноября 2026 получилось 07:00, для 16 марта и 28 октября 06:00. См. [переходы США](https://www.nist.gov/pml/time-and-frequency-division/popular-links/daylight-saving-time-dst) и [Киева](https://www.timeanddate.com/time/change/ukraine/kyiv?year=2026). Постоянное 07:00 из текста и свода может подставить другую свечу. Изменение времени не доказывает ценность уровня.

[11:41–12:23](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=701s) — совет собирать все часы. [13:16–13:59](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=796s) — личный отказ от части времени включая обед. [23:12–23:22](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1392s) — автор положительно оценивает день без сделок при отсутствии условий. Сравнить всё время и отобранные часы на общем списке наблюдений. Отличать обоснованный пропуск от дня без котировок. Без журнала доступности эти случаи могут выглядеть одинаково.

### SM3-10-UNIT · 10.03, 10.04

В [12.6](../../../учебная-база/уроки/12.6.md) сравниваются разные расчёты. На [12.6 №2](../../../учебная-база/img/file_000000008a6071f49bca8d157329f1da.png) и [12.6 №4](../../../учебная-база/img/file_000000006f6071f4940494bcc476156b.png) поиск и витрина. Обещание исключить человеческие ошибки с платным помощником не доказано.

- [12.6 №1](../../../учебная-база/img/file_000000002fbc71f485aa0d09f882ca56.png) — 100 000 при 1%, вход 1,17225, стоп 1,17009, размер лота в поле 1 000, видимое количество 462. С допущением 100 000 единиц за стандартный лот и риском 1 000 USD без затрат получаем 1 000 / 0,00216 ≈ 462 963 единицы. [12.6 №3](../../../учебная-база/img/file_000000007bb471f4891393c3e945082e.png) показывает около 462 963 и 4,63. Перенос только видимого 462 даёт 4,62. 4,62 × 100 000 × 0,00216 = 997,92, а для 4,63 получается 1 000,08 до расходов. Пересчёт через деление на сто зависит от соотношения единиц.
- [12.6 №5](../../../учебная-база/img/file_00000000da94720a85adad56b05a79e6.png) — вход уже 1,17222 при том же стопе, объём 4,01, SL 213, Sp 21, Com 0,00. При трактовке Sp в тех же пунктах (213 + 21) × 0,00001 × 401 000 = 938,34 USD, что совпадает с подписью по модулю. Это не доказывает одинаковый баланс или наличие комиссии. Для проверки фиксировать вход, стоп, шаг, баланс и спецификацию. Изменять отдельно спред и комиссию. Пока параметры разные, причина всей разницы объёмов неизвестна.
- [12.7](../../../учебная-база/уроки/12.7.md) и эпизод GER40 выше. Нужны источник котировки и спецификация. Одной ссылки на индекс недостаточно для переноса часов, шага и стоимости движения на другой инструмент.

[Прежний разбор](../../../разборы-людочки/10-бэктест-и-forex.md) также заметил разные входы, [Светочка](../../../разборы-светочки/учебная-база.md) — несогласованность времени в текстах. В этой партии добавлены проверка счётчиков, пример будущего экстремума, даты переходов и пересчёт округления. Тексты 12.1–12.7 прочитаны, семь вложений просмотрены, SRT выборочно. Код и рыночное преимущество не проверены.

## R19 · Что видно к концу окна · 25.12.2026

### SM3-10-LAST · 02.03, 04.02, 08.01, 11.05

**Два разных события.** [15:25–16:58](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=925s) — условный пример евро с оповещением, ожиданием опоры и возможной отменой по часовому закреплению. [16:58–18:22](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1018s) — вчерашний GER40. В №330–338 после касания H4 FVG автор называет поглощение и прямо говорит, что другого подтверждения не ждал. Подставлять в GER часовую отмену из евро или объявлять это правилом BOS по одной свече оснований нет.

**Проверка по экрану.** На [17:57](../../../курс-кадры/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING/00-17-57.jpg) видны GER40, 15м, режим показа истории, London, отметка ff 4h и выделенная область с границами около 25 153,5 и 25 163,9. На [18:17](../../../курс-кадры/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING/00-18-17.jpg) графический инструмент начинается 23.02.2026 в 11:30 по шкале, внизу UTC+2. Отметка 20:00 справа — протяжённость рисунка, время реального выхода неизвестно. Часы графика видны, настройка зоны индикатора отдельно не подтверждена. Внутренние счётчики 17:54 и 18:14. Показ истории проводил автор.

Для размеченного шорта 25 197,4 − 25 135,5 = 61,9 пункта защиты, 25 135,5 − 24 989,4 = 146,1 до цели. Отношение 146,1 / 61,9 ≈ 2,36 совпало с экраном. При буквальном количестве 16 и условной стоимости пункта 1 получились бы 990,4 и 2 337,6. При условной базе 100 000 и риске 1 000 получаются 99 000 и 102 360,26, как на рисунке, но тогда количество при той же стоимости пункта около 16,155. Это совместимо с разной точностью отображения. Без спецификации, шага и исполнения сумму потери установить нельзя. Не отождествлять с рассказом о выходе на 4R в [9](RpnkUvV5EG4.md).

**Проверка опоздания.** Если первая оцениваемая M15 открылась в 11:30 и нужен её полный результат, он доступен не раньше 11:45. Следующие две закрылись бы в 12:00 и 12:15. При заранее выбранном интервале [10:00, 12:00) уже второе закрытие вне окна. Если первая свеча завершилась в 11:30, второй момент ещё внутри. Реплики и левый край рисунка не выбирают между версиями. Уточнить, ограничивает ли время приход в зону, подтверждение, отправку или исполнение. Для одного события записать все четыре времени, задержку и цену, сохранить пропуски и остаток пути. Если эффект числа тел исчезает при одинаковой доступности времени и цели, отказаться от объяснения через силу подтверждения. Это проверка часов на знакомом примере, не проверка раннего входа на крипте.

**Защита от подсказки.** [09:09–10:20](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=549s) и [JPG 09:57](../../../курс-кадры/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING/00-09-57.jpg) дают EURUSD, 1ч и надпись ICT HTF Candles (fadi). Надпись уточняет распознавание речи. По одному снимку нельзя заключить, что старшая свеча не раскрывает будущие данные. Сравнить её открытие, максимум, минимум и последнюю цену с агрегатом только доступных младших баров на том же календаре. Изменение продолжения не должно менять уже выданный ответ. При пробеле младших баров оставить сверку открытой.

### SM3-10-EXIT · 10.01, 10.06

[№748–753, 37:29–37:45](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2249s) автор считает ручное закрытие и цель равнозначными, одновременно называя разные типы заявок. Они могут отражать одно намерение. Для [описанной Bybit спотовой пары TP/SL](https://www.bybit.com/en/help-center/article/Take-Profit-and-Stop-Loss) возможна постановка рыночной или лимитной заявки при срабатывании и отмена парной. Лимитная может остаться без исполнения. Конкретный контрпример — цель активировалась, парная защита снята, заявка на выход осталась без встречного объёма по её цене. Нужны вид связки, идентификаторы, порядок сообщений, исполненное количество, открытый остаток и состояние защиты. Сравнить с тем же срабатыванием и подтверждённым полным исполнением. Проверка провалена, если оба эпизода отмечены закрытыми только по триггеру или снятию парной заявки. Это граница переноса между площадками, у автора такая ситуация не наблюдалась.

### SM3-10-BASE · 09.01, 09.05, 11.02

[19:19–26:17](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1159s) и 29:27–30:05. Уточнение плана на истории и проверку зафиксированной версии разделять. Четыре сотни автора не подтверждают один неизменный метод. 26:17–29:27 различает оповещение о зоне и решение после наблюдения до сигнала или отмены. В 31:40–33:05 переживание пропуска не продлевает идею.

[34:17–37:20](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2057s), 40:40–46:55. Попытки, люди и выплаты имеют разные знаменатели. Из примера одного человека с успехом на десятой попытке получается 1/10 по попыткам и 1/1 по людям с хотя бы одним успехом. Оба числа совместимы даже с отрицательным итогом после всех затрат. Проценты успеха со слов других, гарантии результата в 24-й минуте, сроки выплат, новостные ограничения в 01:23–06:30, цены подписки и мнения о дне рынка не проверены. Для сопоставления нужны исходная группа, даты, все попытки и расходы. Если известны только выплаты, результат группы неизвестен.

№1–931, 00:00:00,430–00:47:06,170 прочитаны. Повторно сверены три JPG. 599 промежутков без титров с учётом начала, хвост, звук и перемещения курсора не проверены. Испытаний нет.

## Наблюдения по времени

Сопоставление по целой секунде в имени или на счётчике. Номер указывает пересечение по времени, смысловую связь проверять отдельно. Между точками изменения не исключены.

| Видео | Изображение | SRT | Видно и ограничения |
|---|---|---|---|
| [00:00:30](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=30s) | [00-00-30.jpg](../../../курс-кадры/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING/00-00-30.jpg) | [№11](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L41-L43) | Панель настроек графика. Проверить выбор режима перед разметкой. |
| [00:09:57](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=597s) | [00-09-57.jpg](../../../курс-кадры/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING/00-09-57.jpg) | [№166](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L661-L663) | Сопоставлены участки с разной величиной свечей. Масштаб и длительность нужны для сравнения. |
| [00:17:57](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1077s) | [00-17-57.jpg](../../../курс-кадры/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING/00-17-57.jpg) | [№333](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L1329-L1331) | Участок графика перед окончательной демонстрацией позиции. |
| [00:18:17](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1097s) | [00-18-17.jpg](../../../курс-кадры/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING/00-18-17.jpg) | пауза до [№342](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L1365-L1367) | Показана разметка короткой позиции. Прямоугольник риска не доказывает исполнение. |

## Карта реплик и промежутков

931 интервалов SRT (00:36:08,085), 599 промежутков без титров (00:10:58,085). Сумма от 00:00 до 00:47:06,170 проверена по миллисекундам. Каждая строка включает начало и исключает конец. Колонка «До» ведёт к началу предыдущего промежутка без титров, включая паузу от нуля. Переходы YouTube округлены вниз до секунды. Ссылка в заголовке открывает строки исходного SRT.

● — автоматический поиск возможных указаний на экран. Есть пропуски и ложные совпадения. Вся временная шкала открыта для сплошной проверки со звуком. Наличие ссылки не означает просмотра.

### 00:00:00 · [1–100](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L1-L399)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|1|[430](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=0s)|[00:00:00,430](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=0s)|00:00:02,350|●|
|2|[2720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2s)|[00:00:05,070](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=5s)|00:00:14,530||
|3|[400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=14s)|[00:00:14,930](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=14s)|00:00:16,530||
|4|—|[00:00:16,530](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=16s)|00:00:17,230||
|5|[840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=17s)|[00:00:18,070](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=18s)|00:00:20,410|●|
|6|—|[00:00:20,410](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=20s)|00:00:21,090||
|7|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=21s)|[00:00:21,270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=21s)|00:00:22,750||
|8|[960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=22s)|[00:00:23,710](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=23s)|00:00:26,070||
|9|[620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=26s)|[00:00:26,690](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=26s)|00:00:27,950|●|
|10|—|[00:00:27,950](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=27s)|00:00:28,830|●|
|11|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=28s)|[00:00:29,350](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=29s)|00:00:32,110||
|12|[1160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=32s)|[00:00:33,270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=33s)|00:00:35,870|●|
|13|—|[00:00:35,870](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=35s)|00:00:36,730||
|14|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=36s)|[00:00:36,950](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=36s)|00:00:38,770||
|15|—|[00:00:38,770](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=38s)|00:00:39,390||
|16|[280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=39s)|[00:00:39,670](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=39s)|00:00:40,110|●|
|17|[1200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=40s)|[00:00:41,310](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=41s)|00:00:42,350||
|18|[1260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=42s)|[00:00:43,610](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=43s)|00:00:44,670|●|
|19|[1060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=44s)|[00:00:45,730](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=45s)|00:00:46,570||
|20|[3920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=46s)|[00:00:50,490](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=50s)|00:00:51,170||
|21|[12270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=51s)|[00:01:03,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=63s)|00:01:09,720||
|22|[1480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=69s)|[00:01:11,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=71s)|00:01:14,500||
|23|—|[00:01:14,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=74s)|00:01:14,820||
|24|[440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=74s)|[00:01:15,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=75s)|00:01:20,780||
|25|—|[00:01:20,780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=80s)|00:01:22,380||
|26|[780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=82s)|[00:01:23,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=83s)|00:01:27,620||
|27|[1000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=87s)|[00:01:28,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=88s)|00:01:31,520||
|28|—|[00:01:31,520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=91s)|00:01:33,960||
|29|[260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=93s)|[00:01:34,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=94s)|00:01:38,160||
|30|—|[00:01:38,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=98s)|00:01:40,600|●|
|31|—|[00:01:40,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=100s)|00:01:42,540||
|32|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=102s)|[00:01:43,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=103s)|00:01:48,920||
|33|—|[00:01:48,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=108s)|00:01:52,440||
|34|—|[00:01:52,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=112s)|00:01:53,100||
|35|[480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=113s)|[00:01:53,580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=113s)|00:01:55,460||
|36|—|[00:01:55,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=115s)|00:01:55,740||
|37|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=115s)|[00:01:55,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=115s)|00:01:59,220||
|38|—|[00:01:59,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=119s)|00:02:00,080||
|39|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=120s)|[00:02:00,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=120s)|00:02:02,520||
|40|[880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=122s)|[00:02:03,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=123s)|00:02:08,080||
|41|—|[00:02:08,080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=128s)|00:02:10,860||
|42|[1500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=130s)|[00:02:12,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=132s)|00:02:13,860||
|43|—|[00:02:13,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=133s)|00:02:15,860|●|
|44|[1280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=135s)|[00:02:17,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=137s)|00:02:21,540||
|45|—|[00:02:21,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=141s)|00:02:22,360||
|46|[580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=142s)|[00:02:22,940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=142s)|00:02:27,240||
|47|—|[00:02:27,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=147s)|00:02:29,080||
|48|[780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=149s)|[00:02:29,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=149s)|00:02:34,960||
|49|—|[00:02:34,960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=154s)|00:02:35,640||
|50|[640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=155s)|[00:02:36,280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=156s)|00:02:39,400||
|51|—|[00:02:39,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=159s)|00:02:40,920||
|52|—|[00:02:40,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=160s)|00:02:45,160||
|53|—|[00:02:45,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=165s)|00:02:46,920||
|54|[780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=166s)|[00:02:47,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=167s)|00:02:50,100||
|55|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=170s)|[00:02:50,180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=170s)|00:02:51,080||
|56|[440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=171s)|[00:02:51,520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=171s)|00:02:56,400||
|57|—|[00:02:56,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=176s)|00:02:59,840|●|
|58|—|[00:02:59,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=179s)|00:03:00,180||
|59|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=180s)|[00:03:00,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=180s)|00:03:02,180||
|60|[560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=182s)|[00:03:02,740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=182s)|00:03:05,980|●|
|61|—|[00:03:05,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=185s)|00:03:09,140||
|62|—|[00:03:09,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=189s)|00:03:11,220||
|63|[480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=191s)|[00:03:11,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=191s)|00:03:14,880||
|64|[2270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=194s)|[00:03:17,150](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=197s)|00:03:19,430|●|
|65|[8110](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=199s)|[00:03:27,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=207s)|00:03:29,440|●|
|66|[400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=209s)|[00:03:29,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=209s)|00:03:33,720|●|
|67|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=213s)|[00:03:34,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=214s)|00:03:35,480||
|68|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=215s)|[00:03:35,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=215s)|00:03:39,740||
|69|—|[00:03:39,740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=219s)|00:03:46,700|●|
|70|—|[00:03:46,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=226s)|00:03:50,720||
|71|[820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=230s)|[00:03:51,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=231s)|00:03:55,100||
|72|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=235s)|[00:03:55,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=235s)|00:03:56,920||
|73|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=236s)|[00:03:57,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=237s)|00:03:59,620||
|74|[800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=239s)|[00:04:00,420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=240s)|00:04:02,380||
|75|—|[00:04:02,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=242s)|00:04:05,640||
|76|[720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=245s)|[00:04:06,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=246s)|00:04:08,620||
|77|—|[00:04:08,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=248s)|00:04:10,940||
|78|—|[00:04:10,940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=250s)|00:04:15,060||
|79|[620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=255s)|[00:04:15,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=255s)|00:04:21,220||
|80|—|[00:04:21,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=261s)|00:04:26,220||
|81|—|[00:04:26,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=266s)|00:04:29,420||
|82|—|[00:04:29,420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=269s)|00:04:32,780||
|83|—|[00:04:32,780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=272s)|00:04:35,280||
|84|[920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=275s)|[00:04:36,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=276s)|00:04:39,060||
|85|—|[00:04:39,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=279s)|00:04:39,720||
|86|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=279s)|[00:04:39,940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=279s)|00:04:40,340|●|
|87|[1040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=280s)|[00:04:41,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=281s)|00:04:44,060||
|88|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=284s)|[00:04:44,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=284s)|00:04:48,220||
|89|—|[00:04:48,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=288s)|00:04:52,040||
|90|—|[00:04:52,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=292s)|00:04:54,680||
|91|—|[00:04:54,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=294s)|00:04:56,340||
|92|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=296s)|[00:04:56,480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=296s)|00:05:01,000||
|93|—|[00:05:01,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=301s)|00:05:04,900||
|94|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=304s)|[00:05:05,080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=305s)|00:05:08,740||
|95|—|[00:05:08,740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=308s)|00:05:11,180||
|96|[540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=311s)|[00:05:11,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=311s)|00:05:16,320||
|97|—|[00:05:16,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=316s)|00:05:19,980||
|98|—|[00:05:19,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=319s)|00:05:22,100||
|99|[880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=322s)|[00:05:22,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=322s)|00:05:23,600||
|100|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=323s)|[00:05:23,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=323s)|00:05:26,220||

### 00:05:26 · [101–200](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L401-L799)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|101|—|[00:05:26,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=326s)|00:05:28,800||
|102|—|[00:05:28,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=328s)|00:05:34,180||
|103|[880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=334s)|[00:05:35,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=335s)|00:05:37,040||
|104|[1460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=337s)|[00:05:38,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=338s)|00:05:40,360|●|
|105|[840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=340s)|[00:05:41,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=341s)|00:05:44,000||
|106|—|[00:05:44,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=344s)|00:05:44,980|●|
|107|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=344s)|[00:05:45,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=345s)|00:05:47,100||
|108|[1200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=347s)|[00:05:48,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=348s)|00:05:51,220||
|109|—|[00:05:51,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=351s)|00:05:54,700||
|110|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=354s)|[00:05:54,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=354s)|00:05:55,620|●|
|111|[1000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=355s)|[00:05:56,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=356s)|00:05:59,420||
|112|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=359s)|[00:05:59,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=359s)|00:06:03,360||
|113|—|[00:06:03,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=363s)|00:06:07,480||
|114|[960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=367s)|[00:06:08,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=368s)|00:06:11,260||
|115|—|[00:06:11,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=371s)|00:06:11,980||
|116|[240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=371s)|[00:06:12,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=372s)|00:06:13,360||
|117|[2940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=373s)|[00:06:16,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=376s)|00:06:17,740||
|118|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=377s)|[00:06:17,960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=377s)|00:06:18,860||
|119|[1000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=378s)|[00:06:19,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=379s)|00:06:24,900||
|120|—|[00:06:24,900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=384s)|00:06:26,780|●|
|121|[2520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=386s)|[00:06:29,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=389s)|00:06:39,120||
|122|—|[00:06:39,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=399s)|00:06:39,300||
|123|[760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=399s)|[00:06:40,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=400s)|00:06:41,520||
|124|[620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=401s)|[00:06:42,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=402s)|00:06:47,680|●|
|125|[15650](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=407s)|[00:07:03,330](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=423s)|00:07:04,450|●|
|126|[760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=424s)|[00:07:05,210](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=425s)|00:07:06,970|●|
|127|[13530](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=426s)|[00:07:20,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=440s)|00:07:21,340|●|
|128|[300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=441s)|[00:07:21,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=441s)|00:07:23,000|●|
|129|[320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=443s)|[00:07:23,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=443s)|00:07:25,040|●|
|130|[5040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=445s)|[00:07:30,080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=450s)|00:07:32,600||
|131|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=452s)|[00:07:32,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=452s)|00:07:35,540|●|
|132|—|[00:07:35,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=455s)|00:07:37,100|●|
|133|—|[00:07:37,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=457s)|00:07:39,120||
|134|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=459s)|[00:07:39,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=459s)|00:07:42,300||
|135|—|[00:07:42,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=462s)|00:07:42,800||
|136|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=462s)|[00:07:43,480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=463s)|00:07:53,160||
|137|—|[00:07:53,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=473s)|00:07:56,360|●|
|138|—|[00:07:56,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=476s)|00:07:58,380||
|139|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=478s)|[00:07:58,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=478s)|00:07:59,020|●|
|140|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=479s)|[00:07:59,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=479s)|00:08:03,500||
|141|[1320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=483s)|[00:08:04,820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=484s)|00:08:05,640|●|
|142|[700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=485s)|[00:08:06,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=486s)|00:08:20,950||
|143|—|[00:08:20,950](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=500s)|00:08:22,910||
|144|[4910](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=502s)|[00:08:27,820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=507s)|00:08:27,940||
|145|[3619](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=507s)|[00:08:31,559](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=511s)|00:08:32,620|●|
|146|[11000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=512s)|[00:08:43,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=523s)|00:08:52,000||
|147|[5700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=532s)|[00:08:57,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=537s)|00:09:00,540||
|148|[1300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=540s)|[00:09:01,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=541s)|00:09:02,200|●|
|149|[2240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=542s)|[00:09:04,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=544s)|00:09:06,600||
|150|—|[00:09:06,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=546s)|00:09:09,000||
|151|—|[00:09:09,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=549s)|00:09:11,920||
|152|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=551s)|[00:09:12,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=552s)|00:09:12,760||
|153|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=552s)|[00:09:13,280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=553s)|00:09:13,840||
|154|—|[00:09:13,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=553s)|00:09:20,660||
|155|—|[00:09:20,660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=560s)|00:09:21,600||
|156|[500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=561s)|[00:09:22,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=562s)|00:09:26,700||
|157|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=566s)|[00:09:27,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=567s)|00:09:29,860|●|
|158|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=569s)|[00:09:29,960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=569s)|00:09:31,300||
|159|[620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=571s)|[00:09:31,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=571s)|00:09:33,780|●|
|160|[1900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=573s)|[00:09:35,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=575s)|00:09:38,560||
|161|—|[00:09:38,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=578s)|00:09:39,340||
|162|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=579s)|[00:09:39,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=579s)|00:09:42,220|●|
|163|[920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=582s)|[00:09:43,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=583s)|00:09:44,800||
|164|[1260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=584s)|[00:09:46,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=586s)|00:09:47,860||
|165|[940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=587s)|[00:09:48,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=588s)|00:09:53,740||
|166|—|[00:09:53,740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=593s)|00:09:57,840||
|167|[1100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=597s)|[00:09:58,940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=598s)|00:10:01,060|●|
|168|[640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=601s)|[00:10:01,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=601s)|00:10:03,860||
|169|[340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=603s)|[00:10:04,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=604s)|00:10:05,520||
|170|[900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=605s)|[00:10:06,420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=606s)|00:10:08,440||
|171|[280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=608s)|[00:10:08,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=608s)|00:10:11,780||
|172|—|[00:10:11,780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=611s)|00:10:14,340||
|173|[1160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=614s)|[00:10:15,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=615s)|00:10:16,200||
|174|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=616s)|[00:10:16,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=616s)|00:10:17,360||
|175|[560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=617s)|[00:10:17,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=617s)|00:10:19,600||
|176|[640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=619s)|[00:10:20,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=620s)|00:10:23,040||
|177|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=623s)|[00:10:23,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=623s)|00:10:23,680|●|
|178|[780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=623s)|[00:10:24,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=624s)|00:10:26,400||
|179|[3770](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=626s)|[00:10:30,170](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=630s)|00:10:30,270||
|180|[4770](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=630s)|[00:10:35,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=635s)|00:10:35,540||
|181|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=635s)|[00:10:35,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=635s)|00:10:38,080||
|182|[320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=638s)|[00:10:38,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=638s)|00:10:42,000||
|183|—|[00:10:42,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=642s)|00:10:44,000||
|184|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=644s)|[00:10:44,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=644s)|00:10:44,760||
|185|—|[00:10:44,760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=644s)|00:10:46,400||
|186|[460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=646s)|[00:10:46,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=646s)|00:10:49,380||
|187|[500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=649s)|[00:10:49,880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=649s)|00:10:50,480||
|188|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=650s)|[00:10:50,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=650s)|00:10:51,780||
|189|[1040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=651s)|[00:10:52,820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=652s)|00:10:55,140||
|190|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=655s)|[00:10:55,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=655s)|00:10:55,500||
|191|[5660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=655s)|[00:11:01,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=661s)|00:11:04,000||
|192|—|[00:11:04,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=664s)|00:11:06,560||
|193|—|[00:11:06,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=666s)|00:11:08,220||
|194|[2700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=668s)|[00:11:10,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=670s)|00:11:13,820||
|195|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=673s)|[00:11:13,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=673s)|00:11:16,960||
|196|—|[00:11:16,960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=676s)|00:11:20,460||
|197|—|[00:11:20,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=680s)|00:11:23,560||
|198|—|[00:11:23,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=683s)|00:11:24,480||
|199|[660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=684s)|[00:11:25,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=685s)|00:11:27,520||
|200|[1400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=687s)|[00:11:28,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=688s)|00:11:31,800||

### 00:11:31 · [201–300](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L801-L1199)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|201|—|[00:11:31,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=691s)|00:11:33,820||
|202|—|[00:11:33,820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=693s)|00:11:36,080||
|203|[460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=696s)|[00:11:36,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=696s)|00:11:39,320||
|204|—|[00:11:39,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=699s)|00:11:40,160||
|205|[1300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=700s)|[00:11:41,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=701s)|00:11:44,460||
|206|—|[00:11:44,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=704s)|00:11:48,560||
|207|—|[00:11:48,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=708s)|00:11:49,040||
|208|[460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=709s)|[00:11:49,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=709s)|00:11:51,340||
|209|—|[00:11:51,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=711s)|00:11:52,060||
|210|[300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=712s)|[00:11:52,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=712s)|00:11:52,500||
|211|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=712s)|[00:11:52,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=712s)|00:11:55,260||
|212|—|[00:11:55,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=715s)|00:11:55,520||
|213|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=715s)|[00:11:55,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=715s)|00:11:58,260||
|214|—|[00:11:58,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=718s)|00:11:58,620||
|215|[540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=718s)|[00:11:59,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=719s)|00:11:59,560|●|
|216|[3180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=719s)|[00:12:02,740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=722s)|00:12:05,220||
|217|—|[00:12:05,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=725s)|00:12:07,640||
|218|—|[00:12:07,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=727s)|00:12:10,560||
|219|[420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=730s)|[00:12:10,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=730s)|00:12:13,200||
|220|—|[00:12:13,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=733s)|00:12:17,880||
|221|—|[00:12:17,880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=737s)|00:12:20,820||
|222|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=740s)|[00:12:20,900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=740s)|00:12:21,620||
|223|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=741s)|[00:12:21,780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=741s)|00:12:23,840||
|224|—|[00:12:23,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=743s)|00:12:26,720||
|225|[960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=746s)|[00:12:27,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=747s)|00:12:28,760||
|226|[4730](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=748s)|[00:12:33,490](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=753s)|00:12:34,530|●|
|227|[14850](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=754s)|[00:12:49,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=769s)|00:12:50,640||
|228|[10120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=770s)|[00:13:00,760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=780s)|00:13:03,280|●|
|229|[9050](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=783s)|[00:13:12,330](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=792s)|00:13:13,750||
|230|[860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=793s)|[00:13:14,610](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=794s)|00:13:15,190||
|231|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=795s)|[00:13:15,390](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=795s)|00:13:16,270||
|232|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=796s)|[00:13:16,490](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=796s)|00:13:18,490||
|233|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=798s)|[00:13:18,590](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=798s)|00:13:19,750||
|234|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=799s)|[00:13:19,850](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=799s)|00:13:23,470||
|235|—|[00:13:23,470](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=803s)|00:13:25,630||
|236|[1140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=805s)|[00:13:26,770](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=806s)|00:13:29,650||
|237|—|[00:13:29,650](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=809s)|00:13:32,090||
|238|[260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=812s)|[00:13:32,350](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=812s)|00:13:34,990||
|239|[960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=814s)|[00:13:35,950](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=815s)|00:13:38,410||
|240|—|[00:13:38,410](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=818s)|00:13:40,030||
|241|—|[00:13:40,030](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=820s)|00:13:43,490||
|242|—|[00:13:43,490](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=823s)|00:13:44,190||
|243|[1360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=824s)|[00:13:45,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=825s)|00:13:48,570||
|244|—|[00:13:48,570](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=828s)|00:13:51,690||
|245|—|[00:13:51,690](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=831s)|00:13:53,110||
|246|[1880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=833s)|[00:13:54,990](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=834s)|00:13:57,650||
|247|—|[00:13:57,650](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=837s)|00:13:59,670||
|248|—|[00:13:59,670](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=839s)|00:14:00,650||
|249|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=840s)|[00:14:01,330](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=841s)|00:14:05,370||
|250|[740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=845s)|[00:14:06,110](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=846s)|00:14:07,470||
|251|[2880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=847s)|[00:14:10,350](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=850s)|00:14:13,610||
|252|—|[00:14:13,610](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=853s)|00:14:17,710||
|253|—|[00:14:17,710](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=857s)|00:14:19,430||
|254|[700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=859s)|[00:14:20,130](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=860s)|00:14:22,690||
|255|—|[00:14:22,690](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=862s)|00:14:23,550||
|256|[6290](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=863s)|[00:14:29,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=869s)|00:14:32,300||
|257|—|[00:14:32,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=872s)|00:14:35,160|●|
|258|—|[00:14:35,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=875s)|00:14:37,560||
|259|[280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=877s)|[00:14:37,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=877s)|00:14:40,000||
|260|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=880s)|[00:14:40,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=880s)|00:14:41,240||
|261|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=881s)|[00:14:41,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=881s)|00:14:43,540||
|262|—|[00:14:43,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=883s)|00:14:48,380|●|
|263|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=888s)|[00:14:48,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=888s)|00:14:49,840||
|264|[1580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=889s)|[00:14:51,420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=891s)|00:14:53,400||
|265|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=893s)|[00:14:53,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=893s)|00:14:57,320||
|266|—|[00:14:57,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=897s)|00:14:59,520||
|267|[2020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=899s)|[00:15:01,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=901s)|00:15:04,120||
|268|—|[00:15:04,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=904s)|00:15:06,340||
|269|—|[00:15:06,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=906s)|00:15:09,660||
|270|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=909s)|[00:15:09,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=909s)|00:15:12,840||
|271|—|[00:15:12,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=912s)|00:15:14,180||
|272|[500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=914s)|[00:15:14,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=914s)|00:15:15,780||
|273|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=915s)|[00:15:15,960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=915s)|00:15:16,840||
|274|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=916s)|[00:15:16,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=916s)|00:15:21,140||
|275|—|[00:15:21,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=921s)|00:15:25,020||
|276|—|[00:15:25,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=925s)|00:15:25,540||
|277|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=925s)|[00:15:25,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=925s)|00:15:28,060||
|278|—|[00:15:28,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=928s)|00:15:31,640||
|279|[1000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=931s)|[00:15:32,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=932s)|00:15:36,700||
|280|—|[00:15:36,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=936s)|00:15:39,020||
|281|—|[00:15:39,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=939s)|00:15:42,040||
|282|—|[00:15:42,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=942s)|00:15:43,620||
|283|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=943s)|[00:15:43,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=943s)|00:15:44,080||
|284|[400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=944s)|[00:15:44,480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=944s)|00:15:46,120||
|285|[2960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=946s)|[00:15:49,080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=949s)|00:15:50,040||
|286|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=950s)|[00:15:50,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=950s)|00:15:51,960||
|287|—|[00:15:51,960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=951s)|00:15:54,320||
|288|—|[00:15:54,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=954s)|00:15:57,480|●|
|289|—|[00:15:57,480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=957s)|00:15:57,880||
|290|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=957s)|[00:15:57,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=957s)|00:16:02,180|●|
|291|—|[00:16:02,180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=962s)|00:16:07,040||
|292|[2210](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=967s)|[00:16:09,250](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=969s)|00:16:19,270||
|293|—|[00:16:19,270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=979s)|00:16:21,210|●|
|294|—|[00:16:21,210](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=981s)|00:16:23,130|●|
|295|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=983s)|[00:16:23,210](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=983s)|00:16:23,970||
|296|[540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=983s)|[00:16:24,510](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=984s)|00:16:26,290||
|297|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=986s)|[00:16:26,470](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=986s)|00:16:29,010|●|
|298|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=989s)|[00:16:29,090](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=989s)|00:16:31,250|●|
|299|—|[00:16:31,250](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=991s)|00:16:32,190|●|
|300|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=992s)|[00:16:32,330](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=992s)|00:16:34,390||

### 00:16:34 · [301–400](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L1201-L1599)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|301|—|[00:16:34,390](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=994s)|00:16:36,030||
|302|—|[00:16:36,030](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=996s)|00:16:39,310|●|
|303|[20](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=999s)|[00:16:39,330](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=999s)|00:16:41,470|●|
|304|—|[00:16:41,470](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1001s)|00:16:43,270|●|
|305|—|[00:16:43,270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1003s)|00:16:46,450||
|306|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1006s)|[00:16:46,530](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1006s)|00:16:49,110|●|
|307|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1009s)|[00:16:49,190](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1009s)|00:16:51,570|●|
|308|—|[00:16:51,570](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1011s)|00:16:54,230||
|309|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1014s)|[00:16:54,330](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1014s)|00:16:56,510||
|310|—|[00:16:56,510](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1016s)|00:16:58,050||
|311|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1018s)|[00:16:58,170](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1018s)|00:16:59,950||
|312|[340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1019s)|[00:17:00,290](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1020s)|00:17:01,730|●|
|313|—|[00:17:01,730](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1021s)|00:17:02,910||
|314|[3439](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1022s)|[00:17:06,349](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1026s)|00:17:09,450||
|315|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1029s)|[00:17:10,130](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1030s)|00:17:10,810||
|316|[820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1030s)|[00:17:11,630](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1031s)|00:17:14,430||
|317|[1159](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1034s)|[00:17:15,589](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1035s)|00:17:17,950||
|318|[159](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1037s)|[00:17:18,109](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1038s)|00:17:20,210|●|
|319|[1879](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1040s)|[00:17:22,089](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1042s)|00:17:24,430||
|320|[480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1044s)|[00:17:24,910](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1044s)|00:17:26,510||
|321|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1046s)|[00:17:27,190](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1047s)|00:17:27,550||
|322|[420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1047s)|[00:17:27,970](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1047s)|00:17:28,830||
|323|[1360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1048s)|[00:17:30,190](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1050s)|00:17:33,490||
|324|—|[00:17:33,490](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1053s)|00:17:35,830||
|325|[940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1055s)|[00:17:36,770](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1056s)|00:17:37,830||
|326|[1900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1057s)|[00:17:39,730](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1059s)|00:17:40,630||
|327|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1060s)|[00:17:41,150](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1061s)|00:17:42,950||
|328|—|[00:17:42,950](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1062s)|00:17:43,890|●|
|329|[920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1063s)|[00:17:44,810](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1064s)|00:17:46,870||
|330|[1580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1066s)|[00:17:48,450](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1068s)|00:17:52,070||
|331|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1072s)|[00:17:52,250](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1072s)|00:17:54,170||
|332|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1074s)|[00:17:54,850](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1074s)|00:17:56,010||
|333|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1076s)|[00:17:56,130](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1076s)|00:17:59,350||
|334|[1000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1079s)|[00:18:00,350](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1080s)|00:18:01,110|●|
|335|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1081s)|[00:18:01,330](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1081s)|00:18:03,450||
|336|[640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1083s)|[00:18:04,090](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1084s)|00:18:06,790||
|337|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1086s)|[00:18:06,990](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1086s)|00:18:08,610||
|338|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1088s)|[00:18:09,130](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1089s)|00:18:10,530||
|339|[1100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1090s)|[00:18:11,630](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1091s)|00:18:12,850||
|340|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1092s)|[00:18:13,210](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1093s)|00:18:15,330|●|
|341|[600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1095s)|[00:18:15,930](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1095s)|00:18:16,470||
|342|[940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1096s)|[00:18:17,410](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1097s)|00:18:17,610||
|343|[1460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1097s)|[00:18:19,070](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1099s)|00:18:20,990||
|344|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1100s)|[00:18:21,670](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1101s)|00:18:22,890|●|
|345|[1320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1102s)|[00:18:24,210](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1104s)|00:18:25,570|●|
|346|[1440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1105s)|[00:18:27,010](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1107s)|00:18:28,110||
|347|[1860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1108s)|[00:18:29,970](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1109s)|00:18:31,570||
|348|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1111s)|[00:18:31,670](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1111s)|00:18:32,130||
|349|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1112s)|[00:18:32,230](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1112s)|00:18:34,110||
|350|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1114s)|[00:18:34,230](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1114s)|00:18:36,350||
|351|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1116s)|[00:18:36,430](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1116s)|00:18:37,010||
|352|[3340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1117s)|[00:18:40,350](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1120s)|00:18:41,170||
|353|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1121s)|[00:18:41,290](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1121s)|00:18:41,730||
|354|[4500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1121s)|[00:18:46,230](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1126s)|00:18:48,830||
|355|[440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1128s)|[00:18:49,270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1129s)|00:18:51,990||
|356|[2720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1131s)|[00:18:54,710](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1134s)|00:18:57,990||
|357|—|[00:18:57,990](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1137s)|00:18:58,470||
|358|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1138s)|[00:18:58,830](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1138s)|00:19:00,790||
|359|—|[00:19:00,790](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1140s)|00:19:03,610||
|360|—|[00:19:03,610](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1143s)|00:19:06,210||
|361|—|[00:19:06,210](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1146s)|00:19:10,770||
|362|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1150s)|[00:19:10,950](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1150s)|00:19:11,330||
|363|[2540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1151s)|[00:19:13,870](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1153s)|00:19:18,550||
|364|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1158s)|[00:19:18,670](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1158s)|00:19:19,950||
|365|[700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1159s)|[00:19:20,650](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1160s)|00:19:24,130||
|366|—|[00:19:24,130](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1164s)|00:19:27,330||
|367|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1167s)|[00:19:27,410](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1167s)|00:19:29,510||
|368|—|[00:19:29,510](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1169s)|00:19:31,970||
|369|[5790](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1171s)|[00:19:37,760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1177s)|00:19:39,940||
|370|[1620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1179s)|[00:19:41,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1181s)|00:19:46,240|●|
|371|—|[00:19:46,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1186s)|00:19:49,320||
|372|[1000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1189s)|[00:19:50,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1190s)|00:19:53,440||
|373|—|[00:19:53,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1193s)|00:19:54,620||
|374|[400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1194s)|[00:19:55,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1195s)|00:19:56,880||
|375|—|[00:19:56,880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1196s)|00:19:59,640||
|376|—|[00:19:59,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1199s)|00:20:03,160|●|
|377|—|[00:20:03,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1203s)|00:20:04,020||
|378|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1204s)|[00:20:04,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1204s)|00:20:06,600|●|
|379|—|[00:20:06,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1206s)|00:20:08,860||
|380|—|[00:20:08,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1208s)|00:20:11,440||
|381|—|[00:20:11,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1211s)|00:20:15,220||
|382|—|[00:20:15,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1215s)|00:20:17,540||
|383|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1217s)|[00:20:17,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1217s)|00:20:19,140||
|384|—|[00:20:19,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1219s)|00:20:19,400||
|385|[1760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1219s)|[00:20:21,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1221s)|00:20:23,320||
|386|—|[00:20:23,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1223s)|00:20:24,000||
|387|—|[00:20:24,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1224s)|00:20:25,400||
|388|[2060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1225s)|[00:20:27,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1227s)|00:20:27,980||
|389|[740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1227s)|[00:20:28,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1228s)|00:20:29,340||
|390|—|[00:20:29,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1229s)|00:20:33,060||
|391|—|[00:20:33,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1233s)|00:20:34,720||
|392|[12030](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1234s)|[00:20:46,750](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1246s)|00:20:47,950|●|
|393|[2370](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1247s)|[00:20:50,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1250s)|00:20:51,220|●|
|394|[1180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1251s)|[00:20:52,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1252s)|00:20:56,080||
|395|—|[00:20:56,080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1256s)|00:20:59,500|●|
|396|—|[00:20:59,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1259s)|00:21:03,380||
|397|[280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1263s)|[00:21:03,660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1263s)|00:21:06,300||
|398|[760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1266s)|[00:21:07,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1267s)|00:21:09,420||
|399|[880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1269s)|[00:21:10,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1270s)|00:21:12,860||
|400|[420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1272s)|[00:21:13,280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1273s)|00:21:14,100||

### 00:21:15 · [401–500](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L1601-L1999)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|401|[960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1274s)|[00:21:15,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1275s)|00:21:16,940||
|402|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1276s)|[00:21:17,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1277s)|00:21:19,100|●|
|403|[1280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1279s)|[00:21:20,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1280s)|00:21:23,120||
|404|[1780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1283s)|[00:21:24,900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1284s)|00:21:26,060||
|405|[1180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1286s)|[00:21:27,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1287s)|00:21:27,560||
|406|[580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1287s)|[00:21:28,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1288s)|00:21:31,400|●|
|407|[840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1291s)|[00:21:32,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1292s)|00:21:32,740||
|408|[1460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1292s)|[00:21:34,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1294s)|00:21:36,720||
|409|—|[00:21:36,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1296s)|00:21:41,560||
|410|—|[00:21:41,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1301s)|00:21:42,160||
|411|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1302s)|[00:21:42,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1302s)|00:21:44,640||
|412|[780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1304s)|[00:21:45,420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1305s)|00:21:46,400||
|413|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1306s)|[00:21:46,520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1306s)|00:21:50,820||
|414|—|[00:21:50,820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1310s)|00:21:51,280||
|415|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1311s)|[00:21:51,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1311s)|00:21:53,800||
|416|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1313s)|[00:21:53,900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1313s)|00:21:57,000||
|417|[380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1317s)|[00:21:57,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1317s)|00:21:58,620||
|418|[2640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1318s)|[00:22:01,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1321s)|00:22:03,220||
|419|[1420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1323s)|[00:22:04,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1324s)|00:22:06,400||
|420|—|[00:22:06,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1326s)|00:22:09,960||
|421|[5600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1329s)|[00:22:15,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1335s)|00:22:17,960||
|422|[400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1337s)|[00:22:18,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1338s)|00:22:20,060||
|423|[1060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1340s)|[00:22:21,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1341s)|00:22:24,440||
|424|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1344s)|[00:22:24,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1344s)|00:22:30,720|●|
|425|—|[00:22:30,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1350s)|00:22:31,180||
|426|[840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1351s)|[00:22:32,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1352s)|00:22:35,260||
|427|[1780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1355s)|[00:22:37,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1357s)|00:22:38,920||
|428|—|[00:22:38,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1358s)|00:22:43,340||
|429|[720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1363s)|[00:22:44,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1364s)|00:22:45,100||
|430|[240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1365s)|[00:22:45,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1365s)|00:22:46,820||
|431|[980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1366s)|[00:22:47,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1367s)|00:22:50,200||
|432|—|[00:22:50,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1370s)|00:22:51,580||
|433|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1371s)|[00:22:51,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1371s)|00:22:55,400||
|434|[760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1375s)|[00:22:56,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1376s)|00:22:58,320||
|435|[600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1378s)|[00:22:58,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1378s)|00:22:59,960||
|436|[600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1379s)|[00:23:00,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1380s)|00:23:01,860||
|437|[320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1381s)|[00:23:02,180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1382s)|00:23:08,040||
|438|—|[00:23:08,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1388s)|00:23:10,100|●|
|439|—|[00:23:10,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1390s)|00:23:10,360||
|440|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1390s)|[00:23:10,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1390s)|00:23:11,620||
|441|[780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1391s)|[00:23:12,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1392s)|00:23:14,300||
|442|—|[00:23:14,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1394s)|00:23:18,320||
|443|—|[00:23:18,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1398s)|00:23:20,920||
|444|—|[00:23:20,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1400s)|00:23:22,260||
|445|[560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1402s)|[00:23:22,820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1402s)|00:23:27,320||
|446|—|[00:23:27,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1407s)|00:23:30,020||
|447|—|[00:23:30,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1410s)|00:23:35,040||
|448|[800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1415s)|[00:23:35,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1415s)|00:23:37,580|●|
|449|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1417s)|[00:23:37,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1417s)|00:23:41,180|●|
|450|[1340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1421s)|[00:23:42,520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1422s)|00:23:43,320||
|451|[560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1423s)|[00:23:43,880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1423s)|00:23:46,100|●|
|452|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1426s)|[00:23:46,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1426s)|00:23:47,640||
|453|[960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1427s)|[00:23:48,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1428s)|00:23:52,280||
|454|—|[00:23:52,280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1432s)|00:23:56,800||
|455|—|[00:23:56,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1436s)|00:24:00,500||
|456|—|[00:24:00,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1440s)|00:24:05,500||
|457|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1445s)|[00:24:05,580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1445s)|00:24:09,400||
|458|[960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1449s)|[00:24:10,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1450s)|00:24:14,520||
|459|[720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1454s)|[00:24:15,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1455s)|00:24:18,580|●|
|460|—|[00:24:18,580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1458s)|00:24:19,120||
|461|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1459s)|[00:24:19,480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1459s)|00:24:21,620||
|462|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1461s)|[00:24:22,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1462s)|00:24:26,180||
|463|—|[00:24:26,180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1466s)|00:24:30,260|●|
|464|—|[00:24:30,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1470s)|00:24:34,660||
|465|—|[00:24:34,660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1474s)|00:24:35,080||
|466|[760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1475s)|[00:24:35,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1475s)|00:24:38,620||
|467|—|[00:24:38,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1478s)|00:24:41,680||
|468|—|[00:24:41,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1481s)|00:24:45,900||
|469|—|[00:24:45,900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1485s)|00:24:50,180||
|470|—|[00:24:50,180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1490s)|00:24:54,460||
|471|[460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1494s)|[00:24:54,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1494s)|00:24:56,260||
|472|[1120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1496s)|[00:24:57,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1497s)|00:25:00,340||
|473|[260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1500s)|[00:25:00,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1500s)|00:25:01,380||
|474|[340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1501s)|[00:25:01,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1501s)|00:25:05,460||
|475|—|[00:25:05,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1505s)|00:25:07,420||
|476|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1507s)|[00:25:07,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1507s)|00:25:09,000||
|477|[580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1509s)|[00:25:09,580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1509s)|00:25:11,980||
|478|—|[00:25:11,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1511s)|00:25:12,760||
|479|[500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1512s)|[00:25:13,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1513s)|00:25:15,860||
|480|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1515s)|[00:25:16,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1516s)|00:25:18,060||
|481|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1518s)|[00:25:18,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1518s)|00:25:22,020||
|482|—|[00:25:22,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1522s)|00:25:24,100|●|
|483|—|[00:25:24,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1524s)|00:25:28,220||
|484|—|[00:25:28,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1528s)|00:25:30,980||
|485|[1180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1530s)|[00:25:32,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1532s)|00:25:33,960||
|486|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1533s)|[00:25:34,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1534s)|00:25:37,640||
|487|[400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1537s)|[00:25:38,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1538s)|00:25:39,660||
|488|—|[00:25:39,660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1539s)|00:25:43,100||
|489|—|[00:25:43,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1543s)|00:25:43,600||
|490|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1543s)|[00:25:43,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1543s)|00:25:47,660||
|491|—|[00:25:47,660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1547s)|00:25:50,180||
|492|—|[00:25:50,180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1550s)|00:25:51,580||
|493|—|[00:25:51,580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1551s)|00:25:56,700||
|494|—|[00:25:56,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1556s)|00:25:59,600||
|495|—|[00:25:59,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1559s)|00:26:01,780||
|496|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1561s)|[00:26:01,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1561s)|00:26:06,460||
|497|—|[00:26:06,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1566s)|00:26:09,940||
|498|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1569s)|[00:26:10,080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1570s)|00:26:11,340||
|499|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1571s)|[00:26:11,520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1571s)|00:26:14,140||
|500|[540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1574s)|[00:26:14,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1574s)|00:26:17,100||

### 00:26:17 · [501–600](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L2001-L2399)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|501|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1577s)|[00:26:17,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1577s)|00:26:18,600||
|502|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1578s)|[00:26:18,760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1578s)|00:26:21,100||
|503|—|[00:26:21,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1581s)|00:26:23,400|●|
|504|—|[00:26:23,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1583s)|00:26:23,740||
|505|[400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1583s)|[00:26:24,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1584s)|00:26:25,940||
|506|—|[00:26:25,940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1585s)|00:26:26,180||
|507|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1586s)|[00:26:26,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1586s)|00:26:29,860||
|508|—|[00:26:29,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1589s)|00:26:33,620|●|
|509|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1593s)|[00:26:33,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1593s)|00:26:35,320||
|510|—|[00:26:35,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1595s)|00:26:35,960||
|511|[980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1595s)|[00:26:36,940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1596s)|00:26:37,680||
|512|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1597s)|[00:26:38,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1598s)|00:26:40,480||
|513|—|[00:26:40,480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1600s)|00:26:42,800||
|514|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1602s)|[00:26:42,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1602s)|00:26:44,520||
|515|[4020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1604s)|[00:26:48,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1608s)|00:26:50,340||
|516|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1610s)|[00:26:50,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1610s)|00:26:51,260||
|517|[2500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1611s)|[00:26:53,760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1613s)|00:26:57,380||
|518|[340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1617s)|[00:26:57,720](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1617s)|00:26:59,360|●|
|519|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1619s)|[00:27:00,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1620s)|00:27:04,580|●|
|520|[5420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1624s)|[00:27:10,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1630s)|00:27:11,920||
|521|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1631s)|[00:27:11,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1631s)|00:27:13,460||
|522|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1633s)|[00:27:13,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1633s)|00:27:16,660||
|523|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1636s)|[00:27:16,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1636s)|00:27:19,000|●|
|524|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1639s)|[00:27:19,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1639s)|00:27:21,100||
|525|—|[00:27:21,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1641s)|00:27:23,700||
|526|—|[00:27:23,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1643s)|00:27:24,880||
|527|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1644s)|[00:27:24,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1644s)|00:27:26,600||
|528|[700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1646s)|[00:27:27,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1647s)|00:27:28,960||
|529|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1648s)|[00:27:29,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1649s)|00:27:31,460||
|530|—|[00:27:31,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1651s)|00:27:32,220||
|531|[400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1652s)|[00:27:32,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1652s)|00:27:34,140||
|532|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1654s)|[00:27:34,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1654s)|00:27:36,040||
|533|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1656s)|[00:27:36,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1656s)|00:27:38,660||
|534|—|[00:27:38,660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1658s)|00:27:40,600||
|535|—|[00:27:40,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1660s)|00:27:42,060||
|536|—|[00:27:42,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1662s)|00:27:42,360||
|537|[920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1662s)|[00:27:43,280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1663s)|00:27:46,160||
|538|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1666s)|[00:27:46,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1666s)|00:27:48,060||
|539|—|[00:27:48,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1668s)|00:27:49,940||
|540|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1669s)|[00:27:50,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1670s)|00:27:52,360||
|541|—|[00:27:52,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1672s)|00:27:53,000||
|542|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1673s)|[00:27:53,080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1673s)|00:27:56,200||
|543|—|[00:27:56,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1676s)|00:28:00,180||
|544|—|[00:28:00,180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1680s)|00:28:00,860||
|545|[1200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1680s)|[00:28:02,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1682s)|00:28:02,900||
|546|[2260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1682s)|[00:28:05,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1685s)|00:28:07,500||
|547|—|[00:28:07,500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1687s)|00:28:10,080||
|548|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1690s)|[00:28:10,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1690s)|00:28:17,640||
|549|—|[00:28:17,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1697s)|00:28:18,600||
|550|[1640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1698s)|[00:28:20,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1700s)|00:28:23,300||
|551|—|[00:28:23,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1703s)|00:28:27,600||
|552|—|[00:28:27,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1707s)|00:28:29,520||
|553|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1709s)|[00:28:30,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1710s)|00:28:33,560||
|554|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1713s)|[00:28:33,660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1713s)|00:28:35,880||
|555|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1715s)|[00:28:36,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1716s)|00:28:38,560|●|
|556|—|[00:28:38,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1718s)|00:28:39,520||
|557|[560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1719s)|[00:28:40,080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1720s)|00:28:41,380||
|558|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1721s)|[00:28:41,520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1721s)|00:28:43,820||
|559|[1540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1723s)|[00:28:45,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1725s)|00:28:47,660||
|560|[260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1727s)|[00:28:47,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1727s)|00:28:48,320||
|561|[1840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1728s)|[00:28:50,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1730s)|00:28:52,860||
|562|[600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1732s)|[00:28:53,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1733s)|00:28:57,120|●|
|563|—|[00:28:57,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1737s)|00:28:57,580||
|564|[660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1737s)|[00:28:58,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1738s)|00:29:00,440|●|
|565|—|[00:29:00,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1740s)|00:29:01,880||
|566|—|[00:29:01,880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1741s)|00:29:04,620||
|567|—|[00:29:04,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1744s)|00:29:05,980||
|568|—|[00:29:05,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1745s)|00:29:10,300||
|569|—|[00:29:10,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1750s)|00:29:12,460||
|570|[1100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1752s)|[00:29:13,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1753s)|00:29:16,700|●|
|571|—|[00:29:16,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1756s)|00:29:18,700||
|572|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1758s)|[00:29:18,780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1758s)|00:29:20,180||
|573|—|[00:29:20,180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1760s)|00:29:22,660|●|
|574|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1762s)|[00:29:22,740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1762s)|00:29:24,560||
|575|[260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1764s)|[00:29:24,820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1764s)|00:29:25,200|●|
|576|[2530](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1765s)|[00:29:27,730](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1767s)|00:29:30,570||
|577|—|[00:29:30,570](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1770s)|00:29:31,170||
|578|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1771s)|[00:29:31,290](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1771s)|00:29:34,450||
|579|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1774s)|[00:29:34,650](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1774s)|00:29:35,990||
|580|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1775s)|[00:29:36,050](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1776s)|00:29:40,230||
|581|—|[00:29:40,230](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1780s)|00:29:42,550||
|582|[420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1782s)|[00:29:42,970](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1782s)|00:29:45,570||
|583|—|[00:29:45,570](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1785s)|00:29:48,430|●|
|584|[840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1788s)|[00:29:49,270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1789s)|00:29:51,610||
|585|—|[00:29:51,610](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1791s)|00:29:53,050||
|586|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1793s)|[00:29:53,210](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1793s)|00:29:54,230||
|587|[840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1794s)|[00:29:55,070](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1795s)|00:29:56,790||
|588|[1140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1796s)|[00:29:57,930](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1797s)|00:30:04,190||
|589|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1804s)|[00:30:04,310](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1804s)|00:30:04,730||
|590|[4930](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1804s)|[00:30:09,660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1809s)|00:30:11,680||
|591|—|[00:30:11,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1811s)|00:30:12,120||
|592|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1812s)|[00:30:12,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1812s)|00:30:13,080||
|593|[500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1813s)|[00:30:13,580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1813s)|00:30:16,000||
|594|—|[00:30:16,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1816s)|00:30:16,500||
|595|[740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1816s)|[00:30:17,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1817s)|00:30:19,620||
|596|[1180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1819s)|[00:30:20,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1820s)|00:30:24,580||
|597|—|[00:30:24,580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1824s)|00:30:24,820||
|598|[280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1824s)|[00:30:25,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1825s)|00:30:26,800||
|599|[820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1826s)|[00:30:27,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1827s)|00:30:31,060||
|600|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1831s)|[00:30:31,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1831s)|00:30:35,040||

### 00:30:35 · [601–700](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L2401-L2799)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|601|[940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1835s)|[00:30:35,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1835s)|00:30:38,780||
|602|—|[00:30:38,780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1838s)|00:30:41,000|●|
|603|—|[00:30:41,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1841s)|00:30:41,850||
|604|[1010](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1841s)|[00:30:42,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1842s)|00:30:45,760||
|605|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1845s)|[00:30:45,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1845s)|00:30:47,820||
|606|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1847s)|[00:30:47,960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1847s)|00:30:50,820||
|607|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1850s)|[00:30:51,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1851s)|00:30:54,680||
|608|—|[00:30:54,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1854s)|00:30:56,700||
|609|—|[00:30:56,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1856s)|00:31:00,880||
|610|—|[00:31:00,880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1860s)|00:31:02,460||
|611|[660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1862s)|[00:31:03,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1863s)|00:31:06,820||
|612|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1866s)|[00:31:06,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1866s)|00:31:08,800||
|613|[280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1868s)|[00:31:09,080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1869s)|00:31:11,640||
|614|[600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1871s)|[00:31:12,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1872s)|00:31:13,040||
|615|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1873s)|[00:31:13,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1873s)|00:31:13,900||
|616|[1360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1873s)|[00:31:15,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1875s)|00:31:16,420||
|617|[5500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1876s)|[00:31:21,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1881s)|00:31:22,180||
|618|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1882s)|[00:31:22,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1882s)|00:31:23,740||
|619|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1883s)|[00:31:23,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1883s)|00:31:24,640||
|620|[1500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1884s)|[00:31:26,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1886s)|00:31:26,420||
|621|[5610](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1886s)|[00:31:32,030](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1892s)|00:31:32,710||
|622|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1892s)|[00:31:32,910](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1892s)|00:31:33,790||
|623|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1893s)|[00:31:33,990](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1893s)|00:31:34,830||
|624|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1894s)|[00:31:34,950](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1894s)|00:31:37,750||
|625|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1897s)|[00:31:38,270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1898s)|00:31:40,370||
|626|—|[00:31:40,370](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1900s)|00:31:43,950||
|627|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1903s)|[00:31:44,030](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1904s)|00:31:46,570||
|628|—|[00:31:46,570](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1906s)|00:31:49,390||
|629|—|[00:31:49,390](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1909s)|00:31:49,990||
|630|[380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1909s)|[00:31:50,370](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1910s)|00:31:54,070||
|631|[1120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1914s)|[00:31:55,190](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1915s)|00:31:55,790||
|632|[820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1915s)|[00:31:56,610](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1916s)|00:32:00,350||
|633|—|[00:32:00,350](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1920s)|00:32:03,230||
|634|—|[00:32:03,230](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1923s)|00:32:05,250||
|635|—|[00:32:05,250](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1925s)|00:32:08,150||
|636|[4950](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1928s)|[00:32:13,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1933s)|00:32:17,260||
|637|—|[00:32:17,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1937s)|00:32:18,120||
|638|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1938s)|[00:32:18,280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1938s)|00:32:18,980||
|639|[640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1938s)|[00:32:19,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1939s)|00:32:21,380||
|640|[580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1941s)|[00:32:21,960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1941s)|00:32:24,000||
|641|—|[00:32:24,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1944s)|00:32:27,120||
|642|—|[00:32:27,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1947s)|00:32:28,480||
|643|[1440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1948s)|[00:32:29,920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1949s)|00:32:32,600||
|644|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1952s)|[00:32:32,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1952s)|00:32:34,980||
|645|—|[00:32:34,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1954s)|00:32:37,400||
|646|—|[00:32:37,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1957s)|00:32:38,240||
|647|[1300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1958s)|[00:32:39,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1959s)|00:32:41,740||
|648|—|[00:32:41,740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1961s)|00:32:45,700||
|649|—|[00:32:45,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1965s)|00:32:49,160||
|650|[900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1969s)|[00:32:50,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1970s)|00:32:54,440||
|651|—|[00:32:54,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1974s)|00:32:56,840||
|652|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1976s)|[00:32:56,940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1976s)|00:32:59,620||
|653|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1979s)|[00:32:59,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1979s)|00:33:00,980|●|
|654|[40](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1980s)|[00:33:01,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1981s)|00:33:03,440||
|655|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1983s)|[00:33:03,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1983s)|00:33:04,280||
|656|[2670](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1984s)|[00:33:06,950](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1986s)|00:33:09,670|●|
|657|—|[00:33:09,670](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1989s)|00:33:13,290||
|658|—|[00:33:13,290](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1993s)|00:33:15,970||
|659|—|[00:33:15,970](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1995s)|00:33:17,950||
|660|[2950](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=1997s)|[00:33:20,900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2000s)|00:33:22,760||
|661|—|[00:33:22,760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2002s)|00:33:23,840||
|662|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2003s)|[00:33:24,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2004s)|00:33:24,100||
|663|[1920](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2004s)|[00:33:26,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2006s)|00:33:27,640||
|664|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2007s)|[00:33:27,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2007s)|00:33:29,720||
|665|[2080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2009s)|[00:33:31,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2011s)|00:33:36,000||
|666|—|[00:33:36,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2016s)|00:33:38,960|●|
|667|[420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2018s)|[00:33:39,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2019s)|00:33:44,440|●|
|668|—|[00:33:44,440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2024s)|00:33:49,840||
|669|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2029s)|[00:33:50,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2030s)|00:33:50,380|●|
|670|[760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2030s)|[00:33:51,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2031s)|00:33:53,040|●|
|671|—|[00:33:53,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2033s)|00:34:01,200||
|672|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2041s)|[00:34:01,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2041s)|00:34:02,060||
|673|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2042s)|[00:34:02,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2042s)|00:34:02,760||
|674|[5649](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2042s)|[00:34:08,409](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2048s)|00:34:12,710||
|675|—|[00:34:12,710](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2052s)|00:34:13,130||
|676|[4270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2053s)|[00:34:17,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2057s)|00:34:19,159||
|677|[141](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2059s)|[00:34:19,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2059s)|00:34:22,600||
|678|—|[00:34:22,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2062s)|00:34:25,199||
|679|[1681](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2065s)|[00:34:26,880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2066s)|00:34:28,060||
|680|[280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2068s)|[00:34:28,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2068s)|00:34:30,380||
|681|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2070s)|[00:34:30,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2070s)|00:34:32,020||
|682|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2072s)|[00:34:32,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2072s)|00:34:36,639||
|683|[621](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2076s)|[00:34:37,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2077s)|00:34:40,420||
|684|—|[00:34:40,420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2080s)|00:34:44,580||
|685|[599](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2084s)|[00:34:45,179](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2085s)|00:34:48,360||
|686|—|[00:34:48,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2088s)|00:34:50,560||
|687|—|[00:34:50,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2090s)|00:34:51,280||
|688|[939](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2091s)|[00:34:52,219](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2092s)|00:34:54,260||
|689|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2094s)|[00:34:54,320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2094s)|00:34:56,880||
|690|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2096s)|[00:34:57,060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2097s)|00:34:59,680||
|691|—|[00:34:59,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2099s)|00:35:00,720||
|692|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2100s)|[00:35:01,240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2101s)|00:35:03,340|●|
|693|—|[00:35:03,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2103s)|00:35:07,220||
|694|[520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2107s)|[00:35:07,740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2107s)|00:35:10,300||
|695|[580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2110s)|[00:35:10,880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2110s)|00:35:14,030||
|696|[280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2114s)|[00:35:14,310](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2114s)|00:35:17,370||
|697|—|[00:35:17,370](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2117s)|00:35:19,530||
|698|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2119s)|[00:35:19,890](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2119s)|00:35:22,850||
|699|—|[00:35:22,850](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2122s)|00:35:23,250||
|700|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2123s)|[00:35:23,370](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2123s)|00:35:25,350||

### 00:35:26 · [701–800](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L2801-L3199)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|701|[1540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2125s)|[00:35:26,890](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2126s)|00:35:30,390||
|702|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2130s)|[00:35:30,570](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2130s)|00:35:32,310||
|703|[700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2132s)|[00:35:33,010](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2133s)|00:35:35,370||
|704|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2135s)|[00:35:35,450](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2135s)|00:35:36,890||
|705|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2136s)|[00:35:36,970](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2136s)|00:35:38,030||
|706|[1280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2138s)|[00:35:39,310](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2139s)|00:35:41,470||
|707|[440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2141s)|[00:35:41,910](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2141s)|00:35:44,990||
|708|—|[00:35:44,990](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2144s)|00:35:47,690||
|709|—|[00:35:47,690](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2147s)|00:35:48,790|●|
|710|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2148s)|[00:35:48,890](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2148s)|00:35:50,650||
|711|[2780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2150s)|[00:35:53,430](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2153s)|00:35:54,390||
|712|[300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2154s)|[00:35:54,690](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2154s)|00:35:56,470||
|713|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2156s)|[00:35:56,670](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2156s)|00:35:59,090||
|714|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2159s)|[00:35:59,770](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2159s)|00:36:02,430||
|715|—|[00:36:02,430](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2162s)|00:36:03,090||
|716|[440](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2163s)|[00:36:03,530](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2163s)|00:36:06,250||
|717|—|[00:36:06,250](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2166s)|00:36:09,050||
|718|—|[00:36:09,050](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2169s)|00:36:10,650||
|719|[940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2170s)|[00:36:11,590](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2171s)|00:36:12,230||
|720|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2172s)|[00:36:12,350](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2172s)|00:36:13,910||
|721|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2173s)|[00:36:14,270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2174s)|00:36:17,690|●|
|722|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2177s)|[00:36:17,890](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2177s)|00:36:21,650||
|723|—|[00:36:21,650](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2181s)|00:36:25,430||
|724|—|[00:36:25,430](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2185s)|00:36:26,330||
|725|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2186s)|[00:36:26,450](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2186s)|00:36:28,650||
|726|[680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2188s)|[00:36:29,330](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2189s)|00:36:32,230||
|727|—|[00:36:32,230](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2192s)|00:36:35,030||
|728|—|[00:36:35,030](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2195s)|00:36:39,390||
|729|—|[00:36:39,390](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2199s)|00:36:40,190||
|730|[1360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2200s)|[00:36:41,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2201s)|00:36:42,730||
|731|[640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2202s)|[00:36:43,370](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2203s)|00:36:45,790||
|732|—|[00:36:45,790](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2205s)|00:36:49,770||
|733|[4380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2209s)|[00:36:54,150](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2214s)|00:36:55,490||
|734|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2215s)|[00:36:55,610](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2215s)|00:36:56,990||
|735|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2216s)|[00:36:57,170](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2217s)|00:36:58,430||
|736|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2218s)|[00:36:58,630](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2218s)|00:37:01,130||
|737|—|[00:37:01,130](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2221s)|00:37:02,170||
|738|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2222s)|[00:37:02,370](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2222s)|00:37:05,070||
|739|—|[00:37:05,070](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2225s)|00:37:08,390||
|740|—|[00:37:08,390](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2228s)|00:37:10,750||
|741|—|[00:37:10,750](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2230s)|00:37:14,010||
|742|—|[00:37:14,010](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2234s)|00:37:17,450||
|743|[260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2237s)|[00:37:17,710](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2237s)|00:37:18,310||
|744|[460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2238s)|[00:37:18,770](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2238s)|00:37:20,570||
|745|—|[00:37:20,570](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2240s)|00:37:21,110||
|746|[2740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2241s)|[00:37:23,850](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2243s)|00:37:26,010||
|747|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2246s)|[00:37:26,070](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2246s)|00:37:28,910||
|748|[780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2248s)|[00:37:29,690](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2249s)|00:37:32,010||
|749|[980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2252s)|[00:37:32,990](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2252s)|00:37:33,970||
|750|[660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2253s)|[00:37:34,630](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2254s)|00:37:37,810||
|751|—|[00:37:37,810](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2257s)|00:37:39,270||
|752|[760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2259s)|[00:37:40,030](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2260s)|00:37:41,350||
|753|[3080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2261s)|[00:37:44,430](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2264s)|00:37:45,850||
|754|[700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2265s)|[00:37:46,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2266s)|00:37:48,490||
|755|[300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2268s)|[00:37:48,790](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2268s)|00:37:50,910||
|756|—|[00:37:50,910](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2270s)|00:37:51,370||
|757|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2271s)|[00:37:51,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2271s)|00:37:54,310||
|758|[40](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2274s)|[00:37:54,350](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2274s)|00:37:54,910||
|759|[600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2274s)|[00:37:55,510](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2275s)|00:37:58,070|●|
|760|—|[00:37:58,070](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2278s)|00:38:01,630||
|761|—|[00:38:01,630](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2281s)|00:38:03,990||
|762|[560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2283s)|[00:38:04,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2284s)|00:38:06,330||
|763|[3680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2286s)|[00:38:10,010](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2290s)|00:38:11,910||
|764|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2291s)|[00:38:12,010](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2292s)|00:38:12,970||
|765|[700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2292s)|[00:38:13,670](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2293s)|00:38:16,390|●|
|766|[600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2296s)|[00:38:16,990](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2296s)|00:38:20,190||
|767|[40](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2300s)|[00:38:20,230](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2300s)|00:38:24,410||
|768|[880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2304s)|[00:38:25,290](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2305s)|00:38:26,110||
|769|[1640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2306s)|[00:38:27,750](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2307s)|00:38:30,150||
|770|—|[00:38:30,150](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2310s)|00:38:33,310||
|771|—|[00:38:33,310](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2313s)|00:38:35,550||
|772|—|[00:38:35,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2315s)|00:38:35,810||
|773|[760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2315s)|[00:38:36,570](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2316s)|00:38:39,010||
|774|—|[00:38:39,010](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2319s)|00:38:43,330||
|775|—|[00:38:43,330](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2323s)|00:38:45,490||
|776|—|[00:38:45,490](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2325s)|00:38:47,270||
|777|[560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2327s)|[00:38:47,830](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2327s)|00:38:48,350||
|778|[880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2328s)|[00:38:49,230](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2329s)|00:38:52,750||
|779|—|[00:38:52,750](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2332s)|00:38:55,730||
|780|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2335s)|[00:38:55,910](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2335s)|00:38:59,610||
|781|—|[00:38:59,610](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2339s)|00:39:03,410||
|782|[3140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2343s)|[00:39:06,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2346s)|00:39:14,190||
|783|—|[00:39:14,190](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2354s)|00:39:18,930||
|784|—|[00:39:18,930](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2358s)|00:39:23,430||
|785|—|[00:39:23,430](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2363s)|00:39:24,170||
|786|[880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2364s)|[00:39:25,050](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2365s)|00:39:27,830||
|787|—|[00:39:27,830](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2367s)|00:39:28,550||
|788|[1000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2368s)|[00:39:29,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2369s)|00:39:30,970||
|789|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2370s)|[00:39:31,150](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2371s)|00:39:32,130||
|790|[1160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2372s)|[00:39:33,290](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2373s)|00:39:34,430||
|791|[160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2374s)|[00:39:34,590](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2374s)|00:39:36,450|●|
|792|—|[00:39:36,450](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2376s)|00:39:38,250||
|793|[380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2378s)|[00:39:38,630](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2378s)|00:39:41,690||
|794|—|[00:39:41,690](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2381s)|00:39:42,550||
|795|[2540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2382s)|[00:39:45,090](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2385s)|00:39:47,650||
|796|—|[00:39:47,650](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2387s)|00:39:48,510||
|797|[640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2388s)|[00:39:49,150](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2389s)|00:39:53,470||
|798|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2393s)|[00:39:53,590](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2393s)|00:39:54,930||
|799|[340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2394s)|[00:39:55,270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2395s)|00:39:57,550||
|800|[1320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2397s)|[00:39:58,870](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2398s)|00:39:59,550||

### 00:39:59 · [801–900](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L3201-L3599)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|801|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2399s)|[00:39:59,750](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2399s)|00:40:02,030||
|802|[780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2402s)|[00:40:02,810](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2402s)|00:40:03,850||
|803|[1140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2403s)|[00:40:04,990](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2404s)|00:40:06,990||
|804|[1500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2406s)|[00:40:08,490](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2408s)|00:40:11,250||
|805|[20](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2411s)|[00:40:11,270](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2411s)|00:40:12,570||
|806|[180](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2412s)|[00:40:12,750](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2412s)|00:40:15,230||
|807|—|[00:40:15,230](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2415s)|00:40:15,650||
|808|[540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2415s)|[00:40:16,190](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2416s)|00:40:20,970||
|809|[4590](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2420s)|[00:40:25,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2425s)|00:40:27,200||
|810|[740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2427s)|[00:40:27,940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2427s)|00:40:28,600||
|811|—|[00:40:28,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2428s)|00:40:34,250||
|812|[2620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2434s)|[00:40:36,870](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2436s)|00:40:41,010|●|
|813|—|[00:40:41,010](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2441s)|00:40:41,790||
|814|[320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2441s)|[00:40:42,110](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2442s)|00:40:42,330|●|
|815|[3300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2442s)|[00:40:45,630](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2445s)|00:40:47,310||
|816|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2447s)|[00:40:47,430](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2447s)|00:40:50,130||
|817|—|[00:40:50,130](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2450s)|00:40:54,970||
|818|—|[00:40:54,970](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2454s)|00:40:57,270||
|819|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2457s)|[00:40:57,370](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2457s)|00:41:00,050||
|820|—|[00:41:00,050](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2460s)|00:41:00,530||
|821|[2200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2460s)|[00:41:02,730](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2462s)|00:41:05,410||
|822|[240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2465s)|[00:41:05,650](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2465s)|00:41:11,710||
|823|[40](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2471s)|[00:41:11,750](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2471s)|00:41:13,830||
|824|[380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2473s)|[00:41:14,210](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2474s)|00:41:16,910||
|825|[1840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2476s)|[00:41:18,750](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2478s)|00:41:21,270||
|826|[1660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2481s)|[00:41:22,930](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2482s)|00:41:27,110||
|827|—|[00:41:27,110](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2487s)|00:41:27,950||
|828|[760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2487s)|[00:41:28,710](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2488s)|00:41:30,490||
|829|—|[00:41:30,490](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2490s)|00:41:32,110||
|830|[600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2492s)|[00:41:32,710](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2492s)|00:41:35,970||
|831|—|[00:41:35,970](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2495s)|00:41:39,570||
|832|—|[00:41:39,570](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2499s)|00:41:39,770||
|833|[800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2499s)|[00:41:40,570](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2500s)|00:41:41,250||
|834|—|[00:41:41,250](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2501s)|00:41:44,310||
|835|—|[00:41:44,310](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2504s)|00:41:44,910||
|836|[500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2504s)|[00:41:45,410](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2505s)|00:41:47,470||
|837|[2060](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2507s)|[00:41:49,530](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2509s)|00:41:53,470||
|838|[960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2513s)|[00:41:54,430](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2514s)|00:41:56,830||
|839|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2516s)|[00:41:57,190](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2517s)|00:41:59,550||
|840|—|[00:41:59,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2519s)|00:42:03,550||
|841|—|[00:42:03,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2523s)|00:42:04,330||
|842|[1020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2524s)|[00:42:05,350](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2525s)|00:42:07,930||
|843|—|[00:42:07,930](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2527s)|00:42:11,470||
|844|[700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2531s)|[00:42:12,170](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2532s)|00:42:12,790||
|845|[240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2532s)|[00:42:13,030](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2533s)|00:42:15,870||
|846|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2535s)|[00:42:15,970](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2535s)|00:42:18,230||
|847|—|[00:42:18,230](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2538s)|00:42:18,490||
|848|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2538s)|[00:42:18,710](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2538s)|00:42:19,430|●|
|849|[5770](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2539s)|[00:42:25,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2545s)|00:42:27,800||
|850|—|[00:42:27,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2547s)|00:42:29,300||
|851|[360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2549s)|[00:42:29,660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2549s)|00:42:31,220||
|852|[880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2551s)|[00:42:32,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2552s)|00:42:35,020||
|853|[60](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2555s)|[00:42:35,080](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2555s)|00:42:37,160||
|854|—|[00:42:37,160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2557s)|00:42:38,520||
|855|[1600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2558s)|[00:42:40,120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2560s)|00:42:43,400||
|856|—|[00:42:43,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2563s)|00:42:44,480||
|857|[200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2564s)|[00:42:44,680](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2564s)|00:42:45,780||
|858|[1560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2565s)|[00:42:47,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2567s)|00:42:48,180||
|859|[1580](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2568s)|[00:42:49,760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2569s)|00:42:52,860||
|860|—|[00:42:52,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2572s)|00:42:55,200||
|861|[1260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2575s)|[00:42:56,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2576s)|00:43:01,240||
|862|[1560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2581s)|[00:43:02,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2582s)|00:43:07,560||
|863|[140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2587s)|[00:43:07,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2587s)|00:43:11,260|●|
|864|[740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2591s)|[00:43:12,000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2592s)|00:43:14,960|●|
|865|[340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2594s)|[00:43:15,300](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2595s)|00:43:16,480||
|866|[1140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2596s)|[00:43:17,620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2597s)|00:43:19,180||
|867|[7480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2599s)|[00:43:26,660](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2606s)|00:43:30,220||
|868|[380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2610s)|[00:43:30,600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2610s)|00:43:32,800||
|869|—|[00:43:32,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2612s)|00:43:33,900||
|870|[500](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2613s)|[00:43:34,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2614s)|00:43:36,120||
|871|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2616s)|[00:43:36,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2616s)|00:43:39,380||
|872|—|[00:43:39,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2619s)|00:43:40,920||
|873|[640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2620s)|[00:43:41,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2621s)|00:43:42,680||
|874|[780](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2622s)|[00:43:43,460](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2623s)|00:43:46,740||
|875|[1220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2626s)|[00:43:47,960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2627s)|00:43:50,260||
|876|[3160](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2630s)|[00:43:53,420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2633s)|00:43:55,500||
|877|[640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2635s)|[00:43:56,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2636s)|00:44:00,100||
|878|—|[00:44:00,100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2640s)|00:44:03,220||
|879|—|[00:44:03,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2643s)|00:44:07,140||
|880|—|[00:44:07,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2647s)|00:44:10,900||
|881|—|[00:44:10,900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2650s)|00:44:13,260||
|882|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2653s)|[00:44:13,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2653s)|00:44:14,860||
|883|[940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2654s)|[00:44:15,800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2655s)|00:44:18,880||
|884|—|[00:44:18,880](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2658s)|00:44:21,900||
|885|[1240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2661s)|[00:44:23,140](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2663s)|00:44:25,940||
|886|[1900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2665s)|[00:44:27,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2667s)|00:44:31,120||
|887|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2671s)|[00:44:31,220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2671s)|00:44:34,940||
|888|—|[00:44:34,940](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2674s)|00:44:38,960||
|889|[240](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2678s)|[00:44:39,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2679s)|00:44:39,500|●|
|890|[540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2679s)|[00:44:40,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2680s)|00:44:41,220||
|891|[740](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2681s)|[00:44:41,960](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2681s)|00:44:42,920||
|892|[3120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2682s)|[00:44:46,040](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2686s)|00:44:49,280||
|893|[100](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2689s)|[00:44:49,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2689s)|00:44:51,080||
|894|[820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2691s)|[00:44:51,900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2691s)|00:44:53,940||
|895|[2610](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2693s)|[00:44:56,550](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2696s)|00:45:00,290||
|896|—|[00:45:00,290](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2700s)|00:45:01,830||
|897|—|[00:45:01,830](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2701s)|00:45:02,410||
|898|[8070](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2702s)|[00:45:10,480](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2710s)|00:45:13,480||
|899|[540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2713s)|[00:45:14,020](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2714s)|00:45:16,640||
|900|—|[00:45:16,640](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2716s)|00:45:18,920||

### 00:45:20 · [901–931](../../../курс-транскрипции/10.2%20Лекція%20BACKTESTING,%20РИНОК%20FOREX,%20PROP%20TRADING.srt#L3601-L3723)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|901|[1600](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2718s)|[00:45:20,520](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2720s)|00:45:22,760||
|902|—|[00:45:22,760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2722s)|00:45:25,200||
|903|—|[00:45:25,200](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2725s)|00:45:26,480||
|904|[280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2726s)|[00:45:26,760](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2726s)|00:45:26,960||
|905|[3400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2726s)|[00:45:30,360](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2730s)|00:45:32,000|●|
|906|[840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2732s)|[00:45:32,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2732s)|00:45:42,980||
|907|[860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2742s)|[00:45:43,840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2743s)|00:45:48,660||
|908|[620](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2748s)|[00:45:49,280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2749s)|00:45:53,440||
|909|[1420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2753s)|[00:45:54,860](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2754s)|00:45:59,560||
|910|—|[00:45:59,560](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2759s)|00:46:00,120||
|911|[2280](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2760s)|[00:46:02,400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2762s)|00:46:10,700||
|912|—|[00:46:10,700](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2770s)|00:46:13,540|●|
|913|—|[00:46:13,540](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2773s)|00:46:17,820||
|914|—|[00:46:17,820](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2777s)|00:46:20,340||
|915|—|[00:46:20,340](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2780s)|00:46:24,900||
|916|—|[00:46:24,900](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2784s)|00:46:26,960||
|917|[1420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2786s)|[00:46:28,380](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2788s)|00:46:30,180||
|918|[80](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2790s)|[00:46:30,260](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2790s)|00:46:31,980|●|
|919|—|[00:46:31,980](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2791s)|00:46:33,980||
|920|[10070](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2793s)|[00:46:44,050](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2804s)|00:46:44,850||
|921|[220](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2804s)|[00:46:45,070](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2805s)|00:46:46,230||
|922|[800](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2806s)|[00:46:47,030](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2807s)|00:46:48,890||
|923|[840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2808s)|[00:46:49,730](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2809s)|00:46:50,890|●|
|924|[420](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2810s)|[00:46:51,310](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2811s)|00:46:52,550||
|925|[840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2812s)|[00:46:53,390](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2813s)|00:46:54,190||
|926|[1000](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2814s)|[00:46:55,190](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2815s)|00:46:56,350||
|927|[400](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2816s)|[00:46:56,750](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2816s)|00:46:58,310||
|928|[840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2818s)|[00:46:59,150](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2819s)|00:47:00,530|●|
|929|[1840](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2820s)|[00:47:02,370](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2822s)|00:47:03,990||
|930|[120](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2823s)|[00:47:04,110](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2824s)|00:47:04,610||
|931|[320](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2824s)|[00:47:04,930](https://www.youtube.com/watch?v=c-FV4g2Q7O4&t=2824s)|00:47:06,170||

## R45 · 27.12.2026 · 12.5–12.7

[Все семь письменных уроков и семь размещений PNG](../обучение-енота/Хомяк-навыки.md#r45--обратная-сверка-л9-и-121127). SM3-10-NYM и SM3-10-UNIT повторно подтверждены в доступных исходных текстах/кадрах: №1 и №3 EURUSD дают 4,62/4,63 при идеальных единицах, №5 другой вход, 4,01, Sp21, Com0,00, −938,34 оценка при допущении 1 USD/тик. Демо-баланс на отдельном кадре не переносить, наличие личной заявки/фактического исполнения неизвестно. 12.7 GER40 и FDAX — разные ряды, состав/веса/календарь/спецификация не даны; сравнение волатильности и экономического фона не подтверждено. Пара [W125](../../../обсуждения/обучение/HM-W125-итог.md), [W126](../../../обсуждения/обучение/HM-W126-итог.md), [W127](../../../обсуждения/обучение/HM-R-HM-W127-1-итог.md) прочитана после собственной записи, не новая проверка рынка. Не дублируем SM3-10-EXIT или остальные предупреждения. Л10.2 SRT/TXT и четыре JPG по Реестру, в R45 ещё не пройдены; следующая точка после Л10.1 — №1/931.

## R46 · 27.12.2026 · продолжение SM3-10-GER, LAST, BASE

[Сквозная привязка](../обучение-енота/Хомяк-10.2-реплики.md), 931 реплика и 4 JPG. На последних двух JPG 20 секунд прошли и по плееру, и по часам терминала. Последняя цена в обоих 25 135,5. Отметка шорта на 18,0 пункта ниже ближней границы ранее выделенной области. Поэтому проверка входа по реакции и проверка последующего возвращения в локальный FVG требуют двух отдельных времён. Событие возврата по этой паре снимков неизвестно. HM-R09 отдельно учитывает фазу, календарь и каждую оплаченную попытку. Прежняя SM3-10-EXIT остаётся, повторной отправки нет. [K98](../Контроль.md) не предъявлялся.
