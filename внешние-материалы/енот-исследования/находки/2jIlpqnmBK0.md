# 6.2 ІНДИКАТОРИ · сверка

**Срочно для штаба** · SM3-06-SCENE · 11.05. Маркировка примера по ближайшей реплике способна приписать BTC график EURUSD либо неверный таймфрейм. Наличие такой ошибки в Еноте не проверялось.

Между концом №63 (03:37,260) и началом №64 (03:48,700) **11,440 с без титров**. На 03:31 экран чёрный, №62 говорит об этом в 03:34. На 03:36 уже виден EURUSD M15, на 03:41 и 03:46 — BTCUSDT.P H1. Изменение инструмента локализовано между двумя наблюдениями 03:36 и 03:41. Неизвестно, раньше или позже конца №63 оно произошло. Панели результатов одного экрана нельзя связывать с позицией другого. В 03:51 вопрос об OB приходится на BTC. Из этого ещё не следует, что весь ответ 03:57–05:35 относится к одной свече. Часть картинки в плеере перекрывала шапка страницы.

**Правило проверки.** На обеих сторонах разрыва сравнить инструмент, ТФ, ось времени, последнюю видимую свечу и разметку. При несовпадении разорвать связь. Если поменялся лишь масштаб и якоря сохранились, сопоставлять по времени свечи. При скрытом тикере или противоречии возвращать «не установлено». Проверять также короткие паузы. Старый список ≥12 с этот случай пропускает.

**Гипотеза.** На новых, вручную размеченных сменах графика сравнить привязку по времени с привязкой по времени и видимому контексту. Считать ошибочную атрибуцию и необоснованные отказы при одинаковом числе принятых примеров. Отвергнуть улучшение при отсутствии снижения ошибок или при выигрыше за счёт пропуска трудных эпизодов. Один учебный переход уже известен, в слепой экзамен не включать.

[Разбор средних](SM3-06-MA.md) · [сильный и слабый OB](SM3-03-OB.md). Все 158 реплик прочитаны. Параметры линий на 00:04 не установлены. В первую очередь проверить смену между 03:36 и 03:41 и указания на свечи в 03:57–05:35. Не считать 03:31–03:51 непрерывно просмотренными.

[Видео](https://www.youtube.com/watch?v=2jIlpqnmBK0) · [SRT](../../../курс-транскрипции/6.2%20ІНДИКАТОРИ.srt) · [реестр](../Реестр.md) · [журнал](../Ревизия.md). Курс Хомяка, 24.12.2026 — дата сверки. Дата записи не установлена. Плеер показывает 00:08:41. Открыт хвост от 00:08:39,200 до конца.

## R12 · SM3-06-SOURCE · Уверенность в словах и в правиле · 11.05, 12.04

Прочитаны по порядку все 158 сегментов [SRT](../../../курс-транскрипции/6.2%20ІНДИКАТОРИ.srt) и весь [DownSub](../../../разборы-людочки/практика/06.2-DownSub.txt). Таймкоды ниже взяты только из SRT. Два распознавания одной беседы. Текст сервиса о подписке служебный.

- [00:10–00:17](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=10s) №2–3. Лектор указывает, что не использовал обсуждаемый инструмент. Его название искажено распознаванием. Затем предлагает сначала изучать много ситуаций. На [01:05–02:12](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=65s) речь о положении относительно 200 и пересечениях средних разных периодов. Не выбирать одну пару по лучшей картинке.
- [02:13–02:23](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=133s) №43–45. Теперь упоминаются Боллинджер и коллега. В двух распознаваниях расходится окончание фразы о том, что сейчас не работает. Не установлено, идёт ли речь о методе, практике коллеги или ошибке распознавания. Отсюда нельзя получить дату деградации индикатора. Нужны звук с контекстом и отдельная статистика. В обещании дальнейшего бэктеста результата пока нет.
- [03:34–03:49](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=214s) чёрный экран и пауза. В тексте DownSub соседство фраз не показывает смены экрана. [03:57–04:33](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=237s) №67–77 в обоих распознаваниях три условия идеального блока — вынос, поглощение одной следующей свечой и FVG. [04:33–05:05](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=273s) первый ослабленный пример с поглощением тела, без полного набора. [05:05–05:38](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=305s) другой вариант с локальным выносом без FVG. Сам лектор допускает работу с последним. При проверке отделить от строгого класса и от OTE письменного 04.2. Разметка [практики №13](SM3-PRACTICE.md) проверяется поэтапно, она не установлена как кадр этой лекции.
- [05:44–08:39](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=344s) разговор об окружении, публикации анализов, неудачах и устойчивости результатов. Обещания результата со временем мотивационные. Полезное условие проверки — до исхода сохранять как опубликованные, так и неудачные и никому не показанные прогнозы. Один-два удачных снимка не дают знаменателя.

**Проверка.** Скрыть у новых случаев третью свечу, затем дать её то с разрывом, то без. Отдельно раскрыть опоры OTE. При первом показе нельзя присваивать идеальный блок только по поглощению. При втором отсутствие FVG и неизвестность FVG должны дать разные объяснения. Если метка меняется от эмоциональной оценки лектора при неизменных условиях, проверка провалена. Сравнение двух версий текста не заменяет проверки звука, особенно №45.

## Наблюдения по времени

Сопоставление по целой секунде в имени или на счётчике. Номер указывает пересечение по времени, смысловую связь проверять отдельно. Между точками изменения не исключены.

| Видео | Изображение | SRT | Видно и ограничения |
|---|---|---|---|
| [00:00:04](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=4s) | плеер | пауза до [№2](../../../курс-транскрипции/6.2%20ІНДИКАТОРИ.srt#L5-L7) | График с несколькими линиями. |
| [00:03:31](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=211s) | плеер | пауза до [№62](../../../курс-транскрипции/6.2%20ІНДИКАТОРИ.srt#L245-L247) | Область видео чёрная. |
| [00:03:36](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=216s) | плеер | пауза до [№63](../../../курс-транскрипции/6.2%20ІНДИКАТОРИ.srt#L249-L251) | EURUSD, 15 мин, разметка позиции, торговых сессий и две панели результатов. |
| [00:03:41](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=221s) | плеер | пауза до [№64](../../../курс-транскрипции/6.2%20ІНДИКАТОРИ.srt#L253-L255) | BTCUSDT.P, 1ч, стрелки и пунктирные варианты. |
| [00:03:46](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=226s) | плеер | пауза до [№64](../../../курс-транскрипции/6.2%20ІНДИКАТОРИ.srt#L253-L255) | BTCUSDT.P, 1ч. Пунктир уходит вправо за последние видимые бары. |
| [00:03:51](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=231s) | плеер | [№65](../../../курс-транскрипции/6.2%20ІНДИКАТОРИ.srt#L257-L259) | BTCUSDT.P, 1ч, SRT уже ставит вопрос о блоке. |

## Карта реплик и промежутков

158 интервалов SRT (00:06:23,009), 96 промежутков без титров (00:02:16,191). Сумма от 00:00 до 00:08:39,200 проверена по миллисекундам. Каждая строка включает начало и исключает конец. Колонка «До» ведёт к началу предыдущего промежутка без титров, включая паузу от нуля. Переходы YouTube округлены вниз до секунды. Ссылка в заголовке открывает строки исходного SRT.

● — автоматический поиск возможных указаний на экран. Есть пропуски и ложные совпадения. Вся временная шкала открыта для сплошной проверки со звуком. Наличие ссылки не означает просмотра.

### 00:00:01 · [1–100](../../../курс-транскрипции/6.2%20ІНДИКАТОРИ.srt#L1-L399)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|1|[1480](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=0s)|[00:00:01,480](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=1s)|00:00:03,500||
|2|[7290](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=3s)|[00:00:10,790](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=10s)|00:00:13,570||
|3|[2260](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=13s)|[00:00:15,830](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=15s)|00:00:17,050||
|4|[540](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=17s)|[00:00:17,590](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=17s)|00:00:20,030|●|
|5|—|[00:00:20,030](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=20s)|00:00:22,550||
|6|—|[00:00:22,550](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=22s)|00:00:24,910|●|
|7|[680](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=24s)|[00:00:25,590](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=25s)|00:00:28,030||
|8|[320](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=28s)|[00:00:28,350](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=28s)|00:00:30,890|●|
|9|[860](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=30s)|[00:00:31,750](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=31s)|00:00:35,130||
|10|—|[00:00:35,130](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=35s)|00:00:35,850||
|11|—|[00:00:35,850](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=35s)|00:00:38,010|●|
|12|[140](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=38s)|[00:00:38,150](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=38s)|00:00:41,130||
|13|[1240](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=41s)|[00:00:42,370](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=42s)|00:00:44,770||
|14|—|[00:00:44,770](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=44s)|00:00:44,990||
|15|[340](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=44s)|[00:00:45,330](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=45s)|00:00:49,090||
|16|—|[00:00:49,090](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=49s)|00:00:51,010||
|17|[60](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=51s)|[00:00:51,070](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=51s)|00:00:52,310||
|18|[440](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=52s)|[00:00:52,750](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=52s)|00:00:54,470||
|19|—|[00:00:54,470](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=54s)|00:00:54,770||
|20|[4730](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=54s)|[00:00:59,500](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=59s)|00:01:02,760||
|21|—|[00:01:02,760](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=62s)|00:01:03,000||
|22|[2430](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=63s)|[00:01:05,430](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=65s)|00:01:06,810||
|23|[1560](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=66s)|[00:01:08,370](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=68s)|00:01:10,810||
|24|[360](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=70s)|[00:01:11,170](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=71s)|00:01:13,370||
|25|—|[00:01:13,370](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=73s)|00:01:16,250||
|26|[420](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=76s)|[00:01:16,670](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=76s)|00:01:20,870||
|27|—|[00:01:20,870](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=80s)|00:01:23,570|●|
|28|—|[00:01:23,570](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=83s)|00:01:29,600||
|29|—|[00:01:29,600](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=89s)|00:01:31,580||
|30|[120](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=91s)|[00:01:31,700](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=91s)|00:01:34,040||
|31|—|[00:01:34,040](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=94s)|00:01:35,920||
|32|—|[00:01:35,920](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=95s)|00:01:36,160||
|33|[860](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=96s)|[00:01:37,020](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=97s)|00:01:42,040||
|34|[60](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=102s)|[00:01:42,100](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=102s)|00:01:43,980||
|35|—|[00:01:43,980](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=103s)|00:01:46,740||
|36|[60](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=106s)|[00:01:46,800](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=106s)|00:01:52,000||
|37|—|[00:01:52,000](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=112s)|00:01:53,840||
|38|[560](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=113s)|[00:01:54,400](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=114s)|00:01:57,240|●|
|39|[1740](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=117s)|[00:01:58,980](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=118s)|00:02:01,460||
|40|—|[00:02:01,460](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=121s)|00:02:03,240||
|41|[1570](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=123s)|[00:02:04,810](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=124s)|00:02:07,370|●|
|42|[5390](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=127s)|[00:02:12,760](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=132s)|00:02:13,500||
|43|[280](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=133s)|[00:02:13,780](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=133s)|00:02:15,040||
|44|[3300](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=135s)|[00:02:18,340](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=138s)|00:02:20,380||
|45|[1040](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=140s)|[00:02:21,420](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=141s)|00:02:22,960||
|46|[3540](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=142s)|[00:02:26,500](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=146s)|00:02:27,080|●|
|47|[5960](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=147s)|[00:02:33,040](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=153s)|00:02:36,420||
|48|—|[00:02:36,420](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=156s)|00:02:40,300||
|49|[860](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=160s)|[00:02:41,160](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=161s)|00:02:43,980|●|
|50|—|[00:02:43,980](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=163s)|00:02:48,260||
|51|—|[00:02:48,260](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=168s)|00:02:51,520||
|52|[60](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=171s)|[00:02:51,580](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=171s)|00:02:55,320||
|53|[720](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=175s)|[00:02:56,040](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=176s)|00:02:57,720||
|54|[1940](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=177s)|[00:02:59,660](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=179s)|00:03:00,280||
|55|[4030](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=180s)|[00:03:04,310](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=184s)|00:03:05,010|●|
|56|[2590](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=185s)|[00:03:07,600](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=187s)|00:03:10,220||
|57|[8540](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=190s)|[00:03:18,760](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=198s)|00:03:22,020||
|58|—|[00:03:22,020](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=202s)|00:03:25,060||
|59|[100](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=205s)|[00:03:25,160](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=205s)|00:03:26,960||
|60|[40](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=206s)|[00:03:27,000](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=207s)|00:03:28,860||
|61|—|[00:03:28,860](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=208s)|00:03:31,000||
|62|[3180](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=211s)|[00:03:34,180](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=214s)|00:03:35,100||
|63|[1820](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=215s)|[00:03:36,920](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=216s)|00:03:37,260||
|64|[11440](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=217s)|[00:03:48,700](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=228s)|00:03:49,420||
|65|[1380](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=229s)|[00:03:50,800](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=230s)|00:03:53,760||
|66|[80](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=233s)|[00:03:53,840](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=233s)|00:03:55,380||
|67|[1640](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=235s)|[00:03:57,020](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=237s)|00:04:00,940||
|68|—|[00:04:00,940](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=240s)|00:04:05,380|●|
|69|[900](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=245s)|[00:04:06,280](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=246s)|00:04:10,260||
|70|—|[00:04:10,260](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=250s)|00:04:14,980||
|71|—|[00:04:14,980](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=254s)|00:04:17,240||
|72|[1640](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=257s)|[00:04:18,880](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=258s)|00:04:19,399||
|73|[241](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=259s)|[00:04:19,640](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=259s)|00:04:21,660|●|
|74|[1020](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=261s)|[00:04:22,680](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=262s)|00:04:27,700||
|75|—|[00:04:27,700](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=267s)|00:04:30,320||
|76|[260](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=270s)|[00:04:30,580](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=270s)|00:04:32,820||
|77|[240](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=272s)|[00:04:33,060](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=273s)|00:04:33,920||
|78|[640](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=273s)|[00:04:34,560](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=274s)|00:04:36,640||
|79|—|[00:04:36,640](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=276s)|00:04:37,360||
|80|—|[00:04:37,360](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=277s)|00:04:39,880|●|
|81|—|[00:04:39,880](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=279s)|00:04:41,860||
|82|—|[00:04:41,860](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=281s)|00:04:43,280||
|83|[320](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=283s)|[00:04:43,600](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=283s)|00:04:44,480||
|84|[100](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=284s)|[00:04:44,580](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=284s)|00:04:47,360||
|85|[120](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=287s)|[00:04:47,480](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=287s)|00:04:52,920||
|86|[720](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=292s)|[00:04:53,640](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=293s)|00:04:55,520||
|87|[180](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=295s)|[00:04:55,700](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=295s)|00:04:59,220||
|88|—|[00:04:59,220](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=299s)|00:05:02,520||
|89|—|[00:05:02,520](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=302s)|00:05:05,300|●|
|90|—|[00:05:05,300](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=305s)|00:05:07,240||
|91|[460](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=307s)|[00:05:07,700](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=307s)|00:05:11,420||
|92|—|[00:05:11,420](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=311s)|00:05:14,920|●|
|93|—|[00:05:14,920](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=314s)|00:05:16,500||
|94|[800](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=316s)|[00:05:17,300](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=317s)|00:05:18,900|●|
|95|—|[00:05:18,900](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=318s)|00:05:19,760||
|96|[180](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=319s)|[00:05:19,940](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=319s)|00:05:22,860||
|97|[80](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=322s)|[00:05:22,940](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=322s)|00:05:25,160||
|98|—|[00:05:25,160](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=325s)|00:05:27,580||
|99|[140](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=327s)|[00:05:27,720](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=327s)|00:05:30,460||
|100|[580](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=330s)|[00:05:31,040](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=331s)|00:05:34,500||

### 00:05:34 · [101–158](../../../курс-транскрипции/6.2%20ІНДИКАТОРИ.srt#L401-L631)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|101|—|[00:05:34,500](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=334s)|00:05:36,300||
|102|[1360](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=336s)|[00:05:37,660](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=337s)|00:05:38,180||
|103|[6680](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=338s)|[00:05:44,860](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=344s)|00:05:45,580|●|
|104|[7080](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=345s)|[00:05:52,660](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=352s)|00:05:55,600||
|105|[240](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=355s)|[00:05:55,840](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=355s)|00:05:58,140||
|106|[240](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=358s)|[00:05:58,380](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=358s)|00:05:59,560||
|107|[760](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=359s)|[00:06:00,320](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=360s)|00:06:04,260||
|108|—|[00:06:04,260](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=364s)|00:06:06,860||
|109|—|[00:06:06,860](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=366s)|00:06:09,340||
|110|[120](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=369s)|[00:06:09,460](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=369s)|00:06:11,460|●|
|111|—|[00:06:11,460](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=371s)|00:06:12,620|●|
|112|[1080](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=372s)|[00:06:13,700](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=373s)|00:06:17,080||
|113|—|[00:06:17,080](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=377s)|00:06:18,540||
|114|[240](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=378s)|[00:06:18,780](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=378s)|00:06:21,100||
|115|—|[00:06:21,100](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=381s)|00:06:25,660||
|116|[140](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=385s)|[00:06:25,800](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=385s)|00:06:28,520||
|117|[80](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=388s)|[00:06:28,600](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=388s)|00:06:29,980||
|118|[620](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=389s)|[00:06:30,600](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=390s)|00:06:32,860||
|119|—|[00:06:32,860](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=392s)|00:06:33,440||
|120|[140](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=393s)|[00:06:33,580](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=393s)|00:06:35,180||
|121|—|[00:06:35,180](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=395s)|00:06:35,420||
|122|[100](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=395s)|[00:06:35,520](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=395s)|00:06:37,160||
|123|[560](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=397s)|[00:06:37,720](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=397s)|00:06:39,580||
|124|—|[00:06:39,580](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=399s)|00:06:46,540||
|125|[2440](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=406s)|[00:06:48,980](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=408s)|00:06:52,340|●|
|126|[600](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=412s)|[00:06:52,940](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=412s)|00:06:56,120||
|127|—|[00:06:56,120](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=416s)|00:06:59,280||
|128|—|[00:06:59,280](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=419s)|00:06:59,400||
|129|[620](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=419s)|[00:07:00,020](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=420s)|00:07:01,120|●|
|130|[140](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=421s)|[00:07:01,260](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=421s)|00:07:04,480||
|131|—|[00:07:04,480](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=424s)|00:07:06,340||
|132|[100](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=426s)|[00:07:06,440](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=426s)|00:07:07,800|●|
|133|—|[00:07:07,800](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=427s)|00:07:09,760||
|134|[260](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=429s)|[00:07:10,020](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=430s)|00:07:11,800||
|135|—|[00:07:11,800](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=431s)|00:07:14,320||
|136|—|[00:07:14,320](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=434s)|00:07:15,820||
|137|[940](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=435s)|[00:07:16,760](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=436s)|00:07:20,180||
|138|[100](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=440s)|[00:07:20,280](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=440s)|00:07:22,620||
|139|[660](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=442s)|[00:07:23,280](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=443s)|00:07:23,560||
|140|[340](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=443s)|[00:07:23,900](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=443s)|00:07:26,740||
|141|[940](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=446s)|[00:07:27,680](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=447s)|00:07:32,000|●|
|142|[920](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=452s)|[00:07:32,920](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=452s)|00:07:36,880||
|143|[340](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=456s)|[00:07:37,220](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=457s)|00:07:39,720||
|144|—|[00:07:39,720](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=459s)|00:07:42,140||
|145|—|[00:07:42,140](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=462s)|00:07:45,900||
|146|—|[00:07:45,900](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=465s)|00:07:52,220||
|147|[160](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=472s)|[00:07:52,380](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=472s)|00:07:53,440||
|148|[880](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=473s)|[00:07:54,320](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=474s)|00:07:55,900||
|149|[360](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=475s)|[00:07:56,260](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=476s)|00:07:59,480||
|150|—|[00:07:59,480](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=479s)|00:08:03,420||
|151|—|[00:08:03,420](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=483s)|00:08:07,160||
|152|—|[00:08:07,160](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=487s)|00:08:10,940||
|153|—|[00:08:10,940](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=490s)|00:08:11,260||
|154|[760](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=491s)|[00:08:12,020](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=492s)|00:08:15,600||
|155|—|[00:08:15,600](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=495s)|00:08:17,460||
|156|[9520](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=497s)|[00:08:26,980](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=506s)|00:08:32,159||
|157|—|[00:08:32,159](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=512s)|00:08:36,559||
|158|—|[00:08:36,559](https://www.youtube.com/watch?v=2jIlpqnmBK0&t=516s)|00:08:39,200|●|


**R47 · 27.12.2026.** [Независимое текстовое сопоставление DownSub](../обучение-енота/Хомяк-6.2-реплики.md#r47--второе-распознавание): весь дополнительный текст, без своих таймкодов, тот же голос, не второе подтверждение. №45 и границы чёрного экрана по-прежнему неизвестны; идеальный/два неполных OB остаются раздельными. Новый A/V НД, Т нет.