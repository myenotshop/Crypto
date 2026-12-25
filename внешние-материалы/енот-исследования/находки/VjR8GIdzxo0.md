# 3.1 Лекція Інструменти для торгівлі · сверка

**Срочно для штаба · 25.12.2026 · R14 · неверная учебная метка.** [04.2, вложение 13](../../../учебная-база/img/file_00000000cc907243968b659d40d86d72.png) в [исходном сообщении](https://github.com/myenotshop/Crypto/blob/1eb681a3f81e0d33a723b276e22e4c7f6a733bf5/учебная-база/оригиналы.json#L1240-L1260) подписано как практический пример №10 ошибочного определения BB. [Разбор Светочки, строка 77](https://github.com/myenotshop/Crypto/blob/1eb681a3f81e0d33a723b276e22e4c7f6a733bf5/разборы-светочки/иллюстрации.md#L77) трактует его как бычий BB с неидеальной отработкой. Это меняет класс до оценки результата. В [3.2, 21:27–22:56](https://www.youtube.com/watch?v=lGQCvRduabM&t=1287s) отдельно разобрана потеря актуальности после проторговки. Проверка — при скрытом продолжении сначала назвать выделенную область и условия формирования, только потом оценивать реакцию. Нельзя считать один слабый результат доказательством ошибочной разметки и наоборот. Попадание этой метки в код, обучение или испытания не установлено.

**Срочно для штаба · 24.12.2026 · R11 · дата применимости правила**  
В [04.3](../../../учебная-база/уроки/04.3.md) после примера №18 причиной гэпа BTC названо закрытие CME на выходные. В [своде](../../../правила/свод-правил.md) сохранилось обобщение про «магнит». Риск — поставить цель на ложном разрыве в данных. В [32:09–32:24](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1929s) SRT №610–615 речь о FVG. Приписывать этому таймкоду расписание CME нельзя. В [04.3 №6](../../../учебная-база/img/file_000000008fec7243a8f645e082c51fe2.png) показан поиск BTC1!, по нему не установить конкретный месяц контракта. Реализация правила в коде и ущерб не установлены.

**Что изменилось.** [Сообщение CME от 1 июня 2026](https://investor.cmegroup.com/news-releases/news-release-details/cme-group-announces-launch-247-cryptocurrency-futures-and) подтверждает запуск торгов по выходным с 29 мая 2026. [FAQ CME, вопросы 4–6](https://www.cmegroup.com/articles/faqs/frequently-asked-questions-cryptocurrency-futures.html) указывает технические перерывы, исключение для Spot-Quoted и перенос торговой даты сделок выходных на следующий рабочий день. Для истории нужен [календарь](https://www.cmegroup.com/trading-hours) конкретного продукта на дату события. Указание на необходимость календаря уже было в [старой сверке](../../../разборы-людочки/03-инструменты-для-торговли.md). Новое здесь — подтверждённая смена режима и ловушка торговой даты. Дату вступления в силу отличать от даты публикации источника, доступного на момент решения.

**Контрпример.** Синтетический ряд одной серии. Пятница 100, в субботу сделки на каждом целом уровне от 101 до 108 и обратно до 104, в понедельник 105. Скрываем выходные и получаем скачок в 5 при уже проторгованных промежуточных уровнях. По оставшимся двум точкам нельзя отличить обрезку графика от перерыва. Узнав только расписание, всё ещё нельзя утверждать, что прошли сделки. Узнав цены, всё ещё нельзя обещать возврат.

**Что проверять первым.** Сопоставить для одной экспирации исходные сделки с точным временем и их копию с фильтром дат. Узнать площадку, продукт, версию календаря, часовой пояс и полноту ленты. Отметить отдельно техническую паузу, смену серии, фильтр и потерю данных. При неизвестной причине оставить наблюдаемую разницу цен, исключить из доказанных разрывов сессии. Любое превращение скрытых сделок в подтверждённый гэп проваливает проверку. Отдельно взять реальные разрывы по обе стороны изменения режима. Сравнить возврат за 1 и 24 часа с контрольными уровнями на том же расстоянии при сходной волатильности и времени суток. Отдельно учитывать незакрытые разрывы и обрывы наблюдения. Если на следующем периоде нет устойчивого преимущества над контролем, гипотезу «магнита» отбросить. Проверка на рынке не проводилась.

SM3-03 · 04.04. [Границы блока и проверка против контроля ширины](SM3-03-OB.md). На 13:08 автор называет случай идеальным. На 19:31 SRT отдельно затрагивает тень. После объяснения группы меняется ширина зоны. Рисованный возврат в 20:51 не является пропущенной реальной заявкой. Сверять также [дополнение в 6.2](2jIlpqnmBK0.md) с 03:57.

[Видео](https://www.youtube.com/watch?v=VjR8GIdzxo0) · [SRT](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt) · [реестр](../Реестр.md) · [журнал](../Ревизия.md). Курс Хомяка, 24.12.2026 — дата сверки. Дата записи не установлена. После 00:46:52,700 фактическую длину остатка проверить в плеере.

## SM3-03-FVG · От первого касания до заполнения · 04.05

[04.3](../../../учебная-база/уроки/04.3.md) и рисунки 1–4. Бычий разрыв между максимумом первой и минимумом третьей свечи, медвежий между максимумом третьей и минимумом первой. Для строгой геометрии верхняя граница должна быть выше нижней. На третьем рисунке отмечена середина, на четвёртом дальняя сторона. 0,5 названо часто достаточным для реакции. Это не полное прохождение зоны. Наличие неисполненных заявок крупного игрока и обещание обязательного возврата ценой картинками не подтверждены. В конце отдельно обсуждается разрыв между торговыми сессиями. Актуальный календарь конкретного контракта здесь не проверялся.

В [42:33–43:43](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2553s) SRT допускает раннюю реакцию на частичном проникновении, на половине или после полного заполнения. Дальний край зависит от стороны подхода. В [44:38–46:03](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2678s) снова обсуждаются все три глубины. На этих минутах неподвижных кадров в проверенной подборке нет. В [лекции 5](HaKCQfD5uDo.md) зона противоположного направления может сначала мешать входу, а потом служить опорой. Глубина касания сама по себе не определяет смену роли.

**Проверка для Енота.** Для закрытых последовательных баров одного потока хранить диапазон и момент завершения третьего бара, затем первое касание, наибольшую долю заполнения со стороны подхода, момент середины и полного прохода. Пример лаборатории — зона 100–104 при подходе сверху и минимуме 103 заполнена на четверть. Минимум 102 даёт половину, 100 полное покрытие. Ни одна из этих отметок сама не доказывает отскок. Отдельно записывать закрытие тела и экстремум. Равные границы не дают интервала, обрыв данных не считать разрывом цены. Если не было касания до окончания наблюдения, не записывать выдуманную дату заполнения.

**Гипотеза.** На одном исходном списке зон сравнить ожидание ближнего края, половины и полного заполнения. Измерять время до каждого события, непосещённые зоны, долю возвратов до выхода за дальний край, задержку и результат на исходную возможность. Контроль — области той же ширины и расстояния без трёхсвечного разрыва. Не засчитывать три вложенные глубины как три независимых успеха. Отвергнуть преимущество середины, если оно исчезает на новых датах после учёта недоходов и издержек. Не установлены срок жизни, точный критерий инверсии и пригодность на секундном масштабе.

## R11 · SM3-03-TEST · Что означает первый тест · 04.04–04.05

[04.2](../../../учебная-база/уроки/04.2.md) приводит 90% как рекомендацию о выборе первого теста. Частота прибыльных попыток из этого не следует. Нет списка исходов, определения успеха и знаменателя. [04.2 №1](../../../учебная-база/img/file_000000000f90720aae92409434534928.png) и [04.2 №2](../../../учебная-база/img/file_00000000c5047246bfad1ab3d9a8b47f.png) дублируются, [04.2 №3](../../../учебная-база/img/file_000000005188720ab6da292f8061229f.png) содержит продолжение. Задать границы с тенями либо заранее описанное исключение до раскрытия продолжения. Отдельно учитывать случай ожидания подтверждения на младшем масштабе и отсутствие возврата.

В [04.2 №9](../../../учебная-база/img/file_00000000780c72468b871ffca9b811b3.png) и [04.2 №10](../../../учебная-база/img/file_00000000232472439f910d4fe39c9c0c.png) различается задержка внутри пробиваемой зоны. Простая смена роли из 03.6 не гарантирует быстрый выход из неё. На [04.2 №16](../../../учебная-база/img/file_0000000094147243ab2d292f5689ef7c.png) отдельно отмечен вынос перед импульсом. Не дорисовывать его для каждого блока. В [04.3](../../../учебная-база/уроки/04.3.md) и [04.3 №3](../../../учебная-база/img/file_000000006120724380e255ec91b56ada.png) различать касание, середину и полное перекрытие. Приведённые рисунки не дают распределения времени ожидания.

Сравнение на повторе — первый и последующий визиты при равной ширине и возрасте зоны, отдельно быстрый и затяжной проход. Не включать последующий визит в условие отбора первого. До просмотра исхода определить границы, срок ожидания, цену отмены и модель издержек. Сравнить с обычной сменой роли уровня без фильтра. Если на следующем периоде разница после затрат неустойчива, дополнительное правило не принимать. Для смены режима CME см. предупреждение в начале.

## R14 · 25.12.2026 · SM3-03-BB · Что меняется после прохода зоны

**04.04, связи 04.05, 02.03, 09.05.** Прочитан весь текст №1–897 (00:17,190–46:52,700). [TXT](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.txt) и SRT совпадают после снятия номеров и времени, пробельных символов и конечного служебного уведомления TXT. 27 851 символ вместе со вступительной пометкой. Три JPG пересмотрены, см. таблицу ниже. Плеер по прямой ссылке недоступен в этом проходе. Речь ниже передана по SRT. В конце №896–897 вопрос о возможном зависании, причину и длительность перерыва установить нельзя. Стыковку с 3.2 не считать непрерывной записью.

| Где | Содержание и граница вывода |
|---|---|
| 03:00–06:09, [04.1](../../../учебная-база/уроки/04.1.md) | 0,5% риска дано как пример заранее выбранного правила. Для доли выигрышей в №101–105 показаны 5/10 и 4/10. Фразу про отношение к проигрышам в №100 нельзя превращать в формулу 4/6. Не определено, как учитывать ещё открытые и нулевые исходы. 100–200 наблюдений не гарантируют точности |
| 08:52–12:42, №161–230 | Закрытие поглощающего бара даёт предварительную версию. Для идеального бычьего OB отдельно искать снятие ключевого минимума, закрытие выше верхней тени и сформированный FVG. Опорная область усиливает версию. В [04.2](../../../учебная-база/уроки/04.2.md) OTE входит в список условий. Не восстанавливать отсутствующую сетку на схеме 13:08 |
| 14:20–17:04, 19:18–20:51, 23:11–23:31 | Допускается расширить низ до более низкой тени из двух. Если ниже первая, остаётся её минимум. Отдельный вариант — вся группа от старта коррекции. На JPG 19:31 и 20:51 изменены границы. Учитывать отдельно приближение ближнего края и отдаление дальнего. Первое меняет частоту теста, второе — расстояние до отмены |
| 21:14–22:28, 24:33–25:51, 27:25–31:43 | H4 на Forex, затем допущен пример без полного перекрытия тени одной свечой. Отсутствие снятия и работа против тренда названы причинами сомнений. Пример с реакцией не делает критерий необязательным во всех версиях. Приоритет связан с направлением и ещё не достигнутыми целями. Перенос на крипту не измерен |
| [32:36–35:46](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1956s), №621–671 | Для перехода OB в breaker показан импульс с FVG. В №665–670 автор допускает неполное размещение FVG внутри OB и последовательные участки без проторговки. Это не разрешает любой разрыв вдали от зоны. В 04.2 обязательна цельность прохода, точная доля пересечения не дана |
| 36:13–37:38, №681–711 | Разобран риск прежней лимитки против старшего контекста, новую сторону рассматривают на следующем возврате. №710–711 похожи на вопрос и отрицательный ответ о полном заполнении. Без аудио нельзя уверенно распределить реплики. Касание дальнего края само не устанавливает инверсию |
| 38:11–40:25, 44:38–46:52 | Старый H1 и ещё значимый дневной контекст могут сосуществовать. Полгода из вопроса не является сроком годности. На H4→M15 названы частичная реакция, остановка у половины с последующим падением, полное заполнение и breaker. Не считать каждую глубину отдельной удачной сделкой |

**Самостоятельный вывод.** Хранить исходный OB и отдельные события касания, прохода, подтверждения FVG и возврата. Например, для зоны 100–104 движение от 106 до 100 и обратно к 105 полностью проходит её до края, но ещё не показывает работу снизу. Если цена проходит ниже 100 с серией перекрывающихся свечей внутри зоны, исчезновение прежней опоры не доказывает появления новой. Сопоставить с [3.2, 21:27–23:24 и 28:51–30:33](lGQCvRduabM.md). В [04.2, вложения 11–13](../../../учебная-база/уроки/04.2.md) размечены бычий, медвежий и ошибочный BB. У двух последних [перекрываются свечи](SM3-BASE-01.md), но различны выделенные уровни.

**Как проверить.** На одном потоке с фиксированным ТФ и заранее отмеченными OB сохранить все подходы, включая случаи без возврата. Сравнить простой выход за край, непрерывный импульс через OB, тот же импульс с частичным и полным размещением FVG внутри. Неподтверждённое закрытие держать отдельно. Для сравнения зафиксировать одинаковое время ожидания третьего бара, ширину области, сторону, возраст и критерий импульса до исхода. Вести долю случаев, где первый возврат прошёл до подтверждения, и долю проходов обратно через всю зону до ближайшей заранее известной цели. Закончить наблюдение на заранее выбранном горизонте, отличать отсутствие события от потери ряда. Если добавка работает только при присвоении позднего подтверждения прошлому касанию или исчезает на новых инструментах при равном времени ожидания, отказаться от неё. Проверка не запускалась.

### Сверка после [самостоятельной записи](https://github.com/myenotshop/Crypto/commit/98086e66ffeaed35e40e4b9630edfa41f95d3304)

- По [эталону, п. 2–3](../Эталон-Хомяк-2026-12-25.md), [Людочке](../../../разборы-людочки/03-инструменты-для-торговли.md) и [Светочке](../../../разборы-светочки/учебная-база.md) важны оба способа работы с OB. Проверка подтверждает различие идеальной и практической разметки, личного предпочтения и разрешённых вариантов.
- В [04.2](https://github.com/myenotshop/Crypto/blob/1eb681a3f81e0d33a723b276e22e4c7f6a733bf5/учебная-база/уроки/04.2.md#L45-L55) практические примеры №8, 9, 10 соответствуют вложениям 11, 12, 13. Для каждого в исходном JSON изображение стоит первым, подпись второй частью того же сообщения. Это снимает неоднозначность порядка вложений. По [схемам 1 и 2](../../../учебная-база/уроки/04.2.md) и 3.1 №665–671 отличать быстрый проход от накопления внутри. Авторская метка ошибочного примера установлена. Момент, с которого он перестал бы рассматривать зону, по статичному рисунку однозначно не восстановлен.
- Ограничение 1–2 свечами в [иллюстрациях](https://github.com/myenotshop/Crypto/blob/1eb681a3f81e0d33a723b276e22e4c7f6a733bf5/разборы-светочки/иллюстрации.md#L75-L77) уже отмечено как допущение. Проверять отдельно двухсвечный импульс и повторную торговлю второй свечой из 3.2 №591–596. Отвергнуть решение по одному числу баров, если оно присваивает им одну роль без оценки траектории. [Свод §3.2](https://github.com/myenotshop/Crypto/blob/1eb681a3f81e0d33a723b276e22e4c7f6a733bf5/правила/свод-правил.md#L312) допускает FVG сразу за блоком. Отдельно проверить отсутствие пересечения, частичное и полное пересечение, так как «не обязательно полностью внутри» само по себе не определяет максимальное расстояние.

## Наблюдения по времени

Сопоставление по целой секунде в имени или на счётчике. Номер указывает пересечение по времени, смысловую связь проверять отдельно. Между точками изменения не исключены.

| Видео | Изображение | SRT | Видно и ограничения |
|---|---|---|---|
| [00:13:08](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=788s) | [00-13-08.jpg](../../../курс-кадры/3.1%20Лекція%20Інструменти%20для%20торгівлі/00-13-08.jpg) | [№237](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L945-L947) | Учебная иллюстрация блока. Отдельно учитывать последующий график. |
| [00:19:31](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1171s) | [00-19-31.jpg](../../../курс-кадры/3.1%20Лекція%20Інструменти%20для%20торгівлі/00-19-31.jpg) | [№356](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L1421-L1423) | Узкое выделение у свечи перед ходом. |
| [00:20:51](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1251s) | [00-20-51.jpg](../../../курс-кадры/3.1%20Лекція%20Інструменти%20для%20торгівлі/00-20-51.jpg) | [№384](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L1533-L1535) | Более широкий блок и рисованный возврат. Путь доходит до широкой области, минуя узкую. |

## Карта реплик и промежутков

897 интервалов SRT (00:38:16,373), 526 промежутков без титров (00:08:36,327). Сумма от 00:00 до 00:46:52,700 проверена по миллисекундам. Каждая строка включает начало и исключает конец. Колонка «До» ведёт к началу предыдущего промежутка без титров, включая паузу от нуля. Переходы YouTube округлены вниз до секунды. Ссылка в заголовке открывает строки исходного SRT.

● — автоматический поиск возможных указаний на экран. Есть пропуски и ложные совпадения. Вся временная шкала открыта для сплошной проверки со звуком. Наличие ссылки не означает просмотра.

### 00:00:17 · [1–100](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L1-L399)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|1|[17190](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=0s)|[00:00:17,190](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=17s)|00:00:19,130||
|2|—|[00:00:19,130](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=19s)|00:00:19,370|●|
|3|[12310](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=19s)|[00:00:31,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=31s)|00:00:38,760|●|
|4|—|[00:00:38,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=38s)|00:00:40,200||
|5|[1480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=40s)|[00:00:41,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=41s)|00:00:44,760||
|6|—|[00:00:44,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=44s)|00:00:45,920||
|7|[660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=45s)|[00:00:46,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=46s)|00:00:48,640||
|8|—|[00:00:48,640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=48s)|00:00:51,280||
|9|—|[00:00:51,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=51s)|00:00:54,360|●|
|10|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=54s)|[00:00:54,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=54s)|00:00:54,920||
|11|[1560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=54s)|[00:00:56,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=56s)|00:00:59,340||
|12|—|[00:00:59,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=59s)|00:01:03,120|●|
|13|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=63s)|[00:01:03,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=63s)|00:01:07,080||
|14|[960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=67s)|[00:01:08,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=68s)|00:01:10,960||
|15|—|[00:01:10,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=70s)|00:01:13,340||
|16|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=73s)|[00:01:13,500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=73s)|00:01:15,640||
|17|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=75s)|[00:01:15,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=75s)|00:01:17,860||
|18|—|[00:01:17,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=77s)|00:01:18,660||
|19|[900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=78s)|[00:01:19,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=79s)|00:01:23,240||
|20|[380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=83s)|[00:01:23,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=83s)|00:01:28,700||
|21|—|[00:01:28,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=88s)|00:01:29,640||
|22|[580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=89s)|[00:01:30,220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=90s)|00:01:33,380||
|23|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=93s)|[00:01:33,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=93s)|00:01:36,380||
|24|[900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=96s)|[00:01:37,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=97s)|00:01:40,980||
|25|—|[00:01:40,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=100s)|00:01:43,200||
|26|—|[00:01:43,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=103s)|00:01:44,500||
|27|—|[00:01:44,500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=104s)|00:01:48,180||
|28|—|[00:01:48,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=108s)|00:01:50,140||
|29|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=110s)|[00:01:50,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=110s)|00:01:52,280|●|
|30|—|[00:01:52,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=112s)|00:01:56,180||
|31|—|[00:01:56,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=116s)|00:01:57,060||
|32|[860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=117s)|[00:01:57,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=117s)|00:02:00,440||
|33|[440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=120s)|[00:02:00,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=120s)|00:02:03,520||
|34|—|[00:02:03,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=123s)|00:02:08,240||
|35|—|[00:02:08,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=128s)|00:02:14,600||
|36|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=134s)|[00:02:14,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=134s)|00:02:17,100||
|37|—|[00:02:17,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=137s)|00:02:20,480||
|38|—|[00:02:20,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=140s)|00:02:26,260||
|39|—|[00:02:26,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=146s)|00:02:28,260||
|40|—|[00:02:28,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=148s)|00:02:29,760||
|41|—|[00:02:29,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=149s)|00:02:32,160||
|42|—|[00:02:32,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=152s)|00:02:34,600||
|43|[320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=154s)|[00:02:34,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=154s)|00:02:38,360||
|44|—|[00:02:38,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=158s)|00:02:40,700||
|45|—|[00:02:40,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=160s)|00:02:45,220||
|46|[440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=165s)|[00:02:45,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=165s)|00:02:49,380||
|47|—|[00:02:49,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=169s)|00:02:51,360||
|48|[820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=171s)|[00:02:52,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=172s)|00:02:54,520||
|49|—|[00:02:54,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=174s)|00:02:56,980||
|50|[1300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=176s)|[00:02:58,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=178s)|00:03:00,860||
|51|—|[00:03:00,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=180s)|00:03:06,060||
|52|—|[00:03:06,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=186s)|00:03:09,580||
|53|[940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=189s)|[00:03:10,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=190s)|00:03:13,480||
|54|[680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=193s)|[00:03:14,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=194s)|00:03:18,340||
|55|—|[00:03:18,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=198s)|00:03:19,560||
|56|—|[00:03:19,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=199s)|00:03:23,220||
|57|—|[00:03:23,220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=203s)|00:03:28,320||
|58|—|[00:03:28,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=208s)|00:03:32,040||
|59|[960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=212s)|[00:03:33,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=213s)|00:03:35,860||
|60|—|[00:03:35,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=215s)|00:03:39,180||
|61|—|[00:03:39,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=219s)|00:03:40,520||
|62|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=220s)|[00:03:41,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=221s)|00:03:42,620||
|63|—|[00:03:42,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=222s)|00:03:45,100||
|64|—|[00:03:45,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=225s)|00:03:47,200||
|65|[240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=227s)|[00:03:47,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=227s)|00:03:50,360||
|66|—|[00:03:50,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=230s)|00:03:50,780||
|67|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=230s)|[00:03:50,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=230s)|00:03:52,240||
|68|[460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=232s)|[00:03:52,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=232s)|00:03:55,540||
|69|—|[00:03:55,540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=235s)|00:03:59,940||
|70|—|[00:03:59,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=239s)|00:04:00,640||
|71|[1260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=240s)|[00:04:01,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=241s)|00:04:04,260||
|72|—|[00:04:04,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=244s)|00:04:04,780||
|73|[900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=244s)|[00:04:05,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=245s)|00:04:10,360||
|74|—|[00:04:10,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=250s)|00:04:15,040||
|75|[880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=255s)|[00:04:15,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=255s)|00:04:19,100||
|76|—|[00:04:19,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=259s)|00:04:22,500||
|77|—|[00:04:22,500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=262s)|00:04:24,840||
|78|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=264s)|[00:04:24,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=264s)|00:04:27,820||
|79|—|[00:04:27,820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=267s)|00:04:30,080||
|80|—|[00:04:30,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=270s)|00:04:35,060||
|81|—|[00:04:35,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=275s)|00:04:39,160||
|82|[660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=279s)|[00:04:39,820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=279s)|00:04:43,760||
|83|—|[00:04:43,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=283s)|00:04:46,900||
|84|—|[00:04:46,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=286s)|00:04:50,940||
|85|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=290s)|[00:04:51,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=291s)|00:04:54,700||
|86|—|[00:04:54,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=294s)|00:04:55,720||
|87|—|[00:04:55,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=295s)|00:04:59,020||
|88|—|[00:04:59,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=299s)|00:05:01,260||
|89|—|[00:05:01,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=301s)|00:05:01,960||
|90|[800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=301s)|[00:05:02,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=302s)|00:05:04,560||
|91|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=304s)|[00:05:04,640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=304s)|00:05:06,580||
|92|—|[00:05:06,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=306s)|00:05:09,600||
|93|[400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=309s)|[00:05:10,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=310s)|00:05:11,720||
|94|[1700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=311s)|[00:05:13,420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=313s)|00:05:17,960||
|95|—|[00:05:17,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=317s)|00:05:21,000||
|96|—|[00:05:21,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=321s)|00:05:25,240||
|97|—|[00:05:25,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=325s)|00:05:25,600||
|98|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=325s)|[00:05:25,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=325s)|00:05:28,160||
|99|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=328s)|[00:05:28,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=328s)|00:05:32,660||
|100|—|[00:05:32,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=332s)|00:05:33,710||

### 00:05:35 · [101–200](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L401-L799)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|101|[1350](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=333s)|[00:05:35,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=335s)|00:05:38,140||
|102|—|[00:05:38,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=338s)|00:05:42,120||
|103|—|[00:05:42,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=342s)|00:05:46,200||
|104|[680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=346s)|[00:05:46,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=346s)|00:05:49,600||
|105|—|[00:05:49,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=349s)|00:05:51,480||
|106|[560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=351s)|[00:05:52,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=352s)|00:05:54,280||
|107|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=354s)|[00:05:54,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=354s)|00:05:57,660||
|108|—|[00:05:57,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=357s)|00:06:03,100||
|109|—|[00:06:03,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=363s)|00:06:03,580||
|110|[2980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=363s)|[00:06:06,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=366s)|00:06:09,480||
|111|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=369s)|[00:06:09,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=369s)|00:06:12,200||
|112|—|[00:06:12,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=372s)|00:06:13,680||
|113|[1260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=373s)|[00:06:14,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=374s)|00:06:16,920||
|114|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=376s)|[00:06:17,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=377s)|00:06:20,640||
|115|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=380s)|[00:06:20,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=380s)|00:06:23,360||
|116|—|[00:06:23,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=383s)|00:06:26,360||
|117|[400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=386s)|[00:06:26,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=386s)|00:06:28,260||
|118|[200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=388s)|[00:06:28,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=388s)|00:06:29,200||
|119|[1000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=389s)|[00:06:30,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=390s)|00:06:34,080||
|120|—|[00:06:34,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=394s)|00:06:38,440||
|121|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=398s)|[00:06:38,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=398s)|00:06:41,600||
|122|—|[00:06:41,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=401s)|00:06:42,140||
|123|[800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=402s)|[00:06:42,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=402s)|00:06:46,520||
|124|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=406s)|[00:06:47,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=407s)|00:06:50,600||
|125|—|[00:06:50,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=410s)|00:06:55,040||
|126|—|[00:06:55,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=415s)|00:06:55,560||
|127|[980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=415s)|[00:06:56,540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=416s)|00:07:01,260||
|128|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=421s)|[00:07:01,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=421s)|00:07:02,200||
|129|[940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=422s)|[00:07:03,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=423s)|00:07:07,980||
|130|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=427s)|[00:07:08,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=428s)|00:07:09,560||
|131|[200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=429s)|[00:07:09,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=429s)|00:07:13,720||
|132|—|[00:07:13,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=433s)|00:07:15,820||
|133|[760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=435s)|[00:07:16,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=436s)|00:07:21,400||
|134|—|[00:07:21,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=441s)|00:07:23,860||
|135|—|[00:07:23,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=443s)|00:07:27,460||
|136|[2300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=447s)|[00:07:29,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=449s)|00:07:32,080||
|137|[560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=452s)|[00:07:32,640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=452s)|00:07:35,760||
|138|—|[00:07:35,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=455s)|00:07:37,780||
|139|—|[00:07:37,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=457s)|00:07:39,860||
|140|—|[00:07:39,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=459s)|00:07:43,640||
|141|—|[00:07:43,640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=463s)|00:07:47,680||
|142|—|[00:07:47,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=467s)|00:07:52,700|●|
|143|—|[00:07:52,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=472s)|00:07:54,540||
|144|[1360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=474s)|[00:07:55,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=475s)|00:07:58,300||
|145|—|[00:07:58,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=478s)|00:08:02,080|●|
|146|—|[00:08:02,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=482s)|00:08:06,000|●|
|147|—|[00:08:06,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=486s)|00:08:08,760|●|
|148|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=488s)|[00:08:08,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=488s)|00:08:11,140||
|149|—|[00:08:11,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=491s)|00:08:12,480||
|150|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=492s)|[00:08:12,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=492s)|00:08:13,720||
|151|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=493s)|[00:08:14,220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=494s)|00:08:16,480||
|152|[440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=496s)|[00:08:16,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=496s)|00:08:19,600||
|153|—|[00:08:19,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=499s)|00:08:28,460||
|154|—|[00:08:28,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=508s)|00:08:33,480||
|155|—|[00:08:33,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=513s)|00:08:34,640||
|156|—|[00:08:34,640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=514s)|00:08:37,740||
|157|—|[00:08:37,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=517s)|00:08:42,539||
|158|—|[00:08:42,539](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=522s)|00:08:47,920||
|159|—|[00:08:47,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=527s)|00:08:48,260||
|160|[640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=528s)|[00:08:48,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=528s)|00:08:52,020||
|161|[620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=532s)|[00:08:52,640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=532s)|00:08:55,480||
|162|—|[00:08:55,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=535s)|00:09:00,060||
|163|—|[00:09:00,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=540s)|00:09:03,700||
|164|—|[00:09:03,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=543s)|00:09:09,660||
|165|—|[00:09:09,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=549s)|00:09:11,980||
|166|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=551s)|[00:09:12,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=552s)|00:09:12,760||
|167|[240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=552s)|[00:09:13,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=553s)|00:09:17,320||
|168|—|[00:09:17,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=557s)|00:09:19,960||
|169|—|[00:09:19,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=559s)|00:09:22,880||
|170|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=562s)|[00:09:23,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=563s)|00:09:26,120||
|171|—|[00:09:26,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=566s)|00:09:29,200||
|172|—|[00:09:29,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=569s)|00:09:32,780||
|173|—|[00:09:32,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=572s)|00:09:33,960||
|174|[440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=573s)|[00:09:34,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=574s)|00:09:38,020||
|175|—|[00:09:38,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=578s)|00:09:41,800||
|176|—|[00:09:41,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=581s)|00:09:42,540||
|177|[1080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=582s)|[00:09:43,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=583s)|00:09:46,480||
|178|—|[00:09:46,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=586s)|00:09:49,260||
|179|—|[00:09:49,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=589s)|00:09:49,700||
|180|[380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=589s)|[00:09:50,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=590s)|00:09:51,060||
|181|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=591s)|[00:09:51,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=591s)|00:09:52,680||
|182|[1200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=592s)|[00:09:53,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=593s)|00:09:58,500||
|183|—|[00:09:58,500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=598s)|00:10:02,280||
|184|—|[00:10:02,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=602s)|00:10:02,620||
|185|[40](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=602s)|[00:10:02,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=602s)|00:10:06,480||
|186|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=606s)|[00:10:06,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=606s)|00:10:08,980||
|187|[600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=608s)|[00:10:09,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=609s)|00:10:12,400|●|
|188|—|[00:10:12,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=612s)|00:10:15,780||
|189|—|[00:10:15,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=615s)|00:10:16,420||
|190|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=616s)|[00:10:16,540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=616s)|00:10:17,200||
|191|[200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=617s)|[00:10:17,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=617s)|00:10:20,120||
|192|—|[00:10:20,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=620s)|00:10:23,200|●|
|193|[580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=623s)|[00:10:23,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=623s)|00:10:26,480||
|194|—|[00:10:26,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=626s)|00:10:31,320|●|
|195|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=631s)|[00:10:31,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=631s)|00:10:36,840||
|196|—|[00:10:36,840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=636s)|00:10:40,540||
|197|—|[00:10:40,540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=640s)|00:10:41,760||
|198|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=641s)|[00:10:41,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=641s)|00:10:45,460||
|199|—|[00:10:45,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=645s)|00:10:46,500|●|
|200|—|[00:10:46,500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=646s)|00:10:53,360||

### 00:10:53 · [201–300](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L801-L1199)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|201|—|[00:10:53,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=653s)|00:10:53,800||
|202|[340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=653s)|[00:10:54,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=654s)|00:10:56,580||
|203|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=656s)|[00:10:56,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=656s)|00:10:57,620||
|204|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=657s)|[00:10:57,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=657s)|00:10:58,280||
|205|[620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=658s)|[00:10:58,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=658s)|00:11:02,280||
|206|—|[00:11:02,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=662s)|00:11:09,830||
|207|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=669s)|[00:11:09,990](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=669s)|00:11:13,530||
|208|—|[00:11:13,530](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=673s)|00:11:20,870||
|209|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=680s)|[00:11:21,370](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=681s)|00:11:24,230||
|210|[300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=684s)|[00:11:24,530](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=684s)|00:11:26,890||
|211|—|[00:11:26,890](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=686s)|00:11:30,010|●|
|212|—|[00:11:30,010](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=690s)|00:11:33,510||
|213|—|[00:11:33,510](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=693s)|00:11:34,010||
|214|[2180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=694s)|[00:11:36,190](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=696s)|00:11:41,230|●|
|215|—|[00:11:41,230](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=701s)|00:11:44,790||
|216|—|[00:11:44,790](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=704s)|00:11:49,270||
|217|[260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=709s)|[00:11:49,530](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=709s)|00:11:53,230||
|218|—|[00:11:53,230](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=713s)|00:11:55,190||
|219|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=715s)|[00:11:55,310](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=715s)|00:11:59,110||
|220|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=719s)|[00:11:59,210](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=719s)|00:12:01,650||
|221|—|[00:12:01,650](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=721s)|00:12:02,390||
|222|[900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=722s)|[00:12:03,290](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=723s)|00:12:06,210|●|
|223|—|[00:12:06,210](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=726s)|00:12:11,330||
|224|—|[00:12:11,330](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=731s)|00:12:17,510||
|225|—|[00:12:17,510](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=737s)|00:12:22,510||
|226|—|[00:12:22,510](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=742s)|00:12:27,170|●|
|227|[440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=747s)|[00:12:27,610](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=747s)|00:12:31,930|●|
|228|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=751s)|[00:12:32,050](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=752s)|00:12:36,250|●|
|229|—|[00:12:36,250](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=756s)|00:12:39,750||
|230|—|[00:12:39,750](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=759s)|00:12:42,230||
|231|—|[00:12:42,230](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=762s)|00:12:42,590||
|232|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=762s)|[00:12:42,690](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=762s)|00:12:46,490|●|
|233|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=766s)|[00:12:46,650](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=766s)|00:12:49,970||
|234|—|[00:12:49,970](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=769s)|00:12:51,070||
|235|[1400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=771s)|[00:12:52,470](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=772s)|00:12:58,570|●|
|236|—|[00:12:58,570](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=778s)|00:13:03,050||
|237|[1840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=783s)|[00:13:04,890](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=784s)|00:13:08,370||
|238|[2850](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=788s)|[00:13:11,220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=791s)|00:13:14,960||
|239|[420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=794s)|[00:13:15,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=795s)|00:13:17,360||
|240|—|[00:13:17,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=797s)|00:13:18,720|●|
|241|[540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=798s)|[00:13:19,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=799s)|00:13:21,860||
|242|[1220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=801s)|[00:13:23,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=803s)|00:13:25,840|●|
|243|—|[00:13:25,840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=805s)|00:13:26,560||
|244|[520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=806s)|[00:13:27,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=807s)|00:13:31,300||
|245|—|[00:13:31,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=811s)|00:13:32,060||
|246|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=812s)|[00:13:32,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=812s)|00:13:34,560||
|247|—|[00:13:34,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=814s)|00:13:36,920||
|248|—|[00:13:36,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=816s)|00:13:37,540|●|
|249|[640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=817s)|[00:13:38,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=818s)|00:13:39,120|●|
|250|[2040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=819s)|[00:13:41,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=821s)|00:13:42,020|●|
|251|[580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=822s)|[00:13:42,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=822s)|00:13:46,960||
|252|—|[00:13:46,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=826s)|00:13:50,180||
|253|—|[00:13:50,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=830s)|00:13:54,820||
|254|—|[00:13:54,820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=834s)|00:13:57,040||
|255|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=837s)|[00:13:57,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=837s)|00:13:59,800||
|256|—|[00:13:59,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=839s)|00:14:01,780||
|257|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=841s)|[00:14:01,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=841s)|00:14:04,020||
|258|—|[00:14:04,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=844s)|00:14:09,800||
|259|—|[00:14:09,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=849s)|00:14:16,340||
|260|[320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=856s)|[00:14:16,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=856s)|00:14:19,900||
|261|[760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=859s)|[00:14:20,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=860s)|00:14:27,200|●|
|262|[800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=867s)|[00:14:28,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=868s)|00:14:32,140||
|263|—|[00:14:32,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=872s)|00:14:33,640||
|264|[1340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=873s)|[00:14:34,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=874s)|00:14:37,400||
|265|—|[00:14:37,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=877s)|00:14:38,060||
|266|[420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=878s)|[00:14:38,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=878s)|00:14:44,980||
|267|—|[00:14:44,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=884s)|00:14:47,960||
|268|—|[00:14:47,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=887s)|00:14:51,340||
|269|[360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=891s)|[00:14:51,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=891s)|00:14:55,480||
|270|—|[00:14:55,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=895s)|00:14:58,180||
|271|[620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=898s)|[00:14:58,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=898s)|00:15:06,100|●|
|272|—|[00:15:06,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=906s)|00:15:08,460||
|273|[1000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=908s)|[00:15:09,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=909s)|00:15:13,180||
|274|—|[00:15:13,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=913s)|00:15:14,060||
|275|[1000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=914s)|[00:15:15,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=915s)|00:15:18,500|●|
|276|—|[00:15:18,500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=918s)|00:15:20,840|●|
|277|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=920s)|[00:15:20,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=920s)|00:15:21,140||
|278|—|[00:15:21,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=921s)|00:15:25,080|●|
|279|—|[00:15:25,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=925s)|00:15:27,560||
|280|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=927s)|[00:15:27,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=927s)|00:15:30,420||
|281|[440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=930s)|[00:15:30,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=930s)|00:15:36,280||
|282|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=936s)|[00:15:36,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=936s)|00:15:40,080||
|283|—|[00:15:40,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=940s)|00:15:42,080||
|284|[720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=942s)|[00:15:42,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=942s)|00:15:46,380||
|285|—|[00:15:46,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=946s)|00:15:51,080||
|286|—|[00:15:51,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=951s)|00:15:51,540||
|287|[260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=951s)|[00:15:51,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=951s)|00:15:54,740||
|288|—|[00:15:54,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=954s)|00:15:58,160||
|289|—|[00:15:58,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=958s)|00:16:00,980||
|290|—|[00:16:00,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=960s)|00:16:02,420||
|291|[220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=962s)|[00:16:02,640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=962s)|00:16:03,420|●|
|292|[520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=963s)|[00:16:03,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=963s)|00:16:06,380|●|
|293|—|[00:16:06,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=966s)|00:16:10,200||
|294|—|[00:16:10,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=970s)|00:16:14,400|●|
|295|—|[00:16:14,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=974s)|00:16:16,960|●|
|296|[540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=976s)|[00:16:17,500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=977s)|00:16:19,100||
|297|[720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=979s)|[00:16:19,820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=979s)|00:16:24,660|●|
|298|—|[00:16:24,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=984s)|00:16:26,960|●|
|299|[1160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=986s)|[00:16:28,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=988s)|00:16:29,720|●|
|300|[1360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=989s)|[00:16:31,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=991s)|00:16:34,120||

### 00:16:35 · [301–400](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L1201-L1599)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|301|[1260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=994s)|[00:16:35,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=995s)|00:16:37,240||
|302|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=997s)|[00:16:37,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=997s)|00:16:39,180||
|303|—|[00:16:39,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=999s)|00:16:41,780||
|304|[600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1001s)|[00:16:42,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1002s)|00:16:45,220||
|305|—|[00:16:45,220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1005s)|00:16:49,220||
|306|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1009s)|[00:16:49,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1009s)|00:16:52,240|●|
|307|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1012s)|[00:16:52,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1012s)|00:16:53,600||
|308|[900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1013s)|[00:16:54,500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1014s)|00:16:58,280||
|309|—|[00:16:58,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1018s)|00:17:01,720||
|310|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1021s)|[00:17:01,820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1021s)|00:17:04,020|●|
|311|—|[00:17:04,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1024s)|00:17:05,020|●|
|312|[799](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1025s)|[00:17:05,819](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1025s)|00:17:08,800||
|313|—|[00:17:08,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1028s)|00:17:12,220||
|314|—|[00:17:12,220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1032s)|00:17:12,740||
|315|—|[00:17:12,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1032s)|00:17:15,119||
|316|—|[00:17:15,119](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1035s)|00:17:16,000||
|317|[5060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1036s)|[00:17:21,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1041s)|00:17:24,060||
|318|—|[00:17:24,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1044s)|00:17:26,920||
|319|[620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1046s)|[00:17:27,540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1047s)|00:17:28,940||
|320|[2680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1048s)|[00:17:31,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1051s)|00:17:33,180||
|321|[980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1053s)|[00:17:34,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1054s)|00:17:35,060|●|
|322|[820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1055s)|[00:17:35,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1055s)|00:17:38,880|●|
|323|[560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1058s)|[00:17:39,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1059s)|00:17:42,240||
|324|—|[00:17:42,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1062s)|00:17:44,240||
|325|[600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1064s)|[00:17:44,840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1064s)|00:17:47,340|●|
|326|[720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1067s)|[00:17:48,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1068s)|00:17:49,940||
|327|[1960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1069s)|[00:17:51,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1071s)|00:17:54,100||
|328|—|[00:17:54,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1074s)|00:17:54,460||
|329|[280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1074s)|[00:17:54,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1074s)|00:17:56,180|●|
|330|—|[00:17:56,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1076s)|00:17:57,320||
|331|[2380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1077s)|[00:17:59,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1079s)|00:18:00,780||
|332|[440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1080s)|[00:18:01,220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1081s)|00:18:02,240||
|333|[1240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1082s)|[00:18:03,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1083s)|00:18:06,080||
|334|—|[00:18:06,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1086s)|00:18:07,540||
|335|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1087s)|[00:18:07,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1087s)|00:18:10,340|●|
|336|—|[00:18:10,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1090s)|00:18:13,660|●|
|337|—|[00:18:13,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1093s)|00:18:14,580||
|338|[880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1094s)|[00:18:15,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1095s)|00:18:20,440|●|
|339|—|[00:18:20,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1100s)|00:18:20,880||
|340|[1020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1100s)|[00:18:21,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1101s)|00:18:27,660|●|
|341|[3050](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1107s)|[00:18:30,710](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1110s)|00:18:31,730|●|
|342|[11260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1111s)|[00:18:42,990](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1122s)|00:18:47,230||
|343|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1127s)|[00:18:47,710](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1127s)|00:18:49,350|●|
|344|[8590](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1129s)|[00:18:57,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1137s)|00:19:01,160|●|
|345|—|[00:19:01,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1141s)|00:19:02,040|●|
|346|[520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1142s)|[00:19:02,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1142s)|00:19:04,420|●|
|347|[1020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1144s)|[00:19:05,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1145s)|00:19:08,460|●|
|348|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1148s)|[00:19:08,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1148s)|00:19:11,300||
|349|[820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1151s)|[00:19:12,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1152s)|00:19:13,480||
|350|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1153s)|[00:19:13,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1153s)|00:19:17,500||
|351|[520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1157s)|[00:19:18,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1158s)|00:19:22,020||
|352|—|[00:19:22,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1162s)|00:19:23,180||
|353|[2540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1163s)|[00:19:25,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1165s)|00:19:28,000|●|
|354|—|[00:19:28,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1168s)|00:19:28,440||
|355|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1168s)|[00:19:28,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1168s)|00:19:29,520|●|
|356|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1169s)|[00:19:29,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1169s)|00:19:31,700||
|357|[1320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1171s)|[00:19:33,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1173s)|00:19:34,200||
|358|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1174s)|[00:19:34,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1174s)|00:19:36,340||
|359|—|[00:19:36,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1176s)|00:19:36,860||
|360|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1176s)|[00:19:37,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1177s)|00:19:41,800|●|
|361|—|[00:19:41,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1181s)|00:19:45,480||
|362|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1185s)|[00:19:45,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1185s)|00:19:49,720|●|
|363|—|[00:19:49,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1189s)|00:19:50,800||
|364|—|[00:19:50,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1190s)|00:19:54,120||
|365|—|[00:19:54,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1194s)|00:19:54,640||
|366|[800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1194s)|[00:19:55,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1195s)|00:19:58,220||
|367|[760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1198s)|[00:19:58,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1198s)|00:20:02,080||
|368|[260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1202s)|[00:20:02,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1202s)|00:20:06,200||
|369|[380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1206s)|[00:20:06,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1206s)|00:20:11,020||
|370|—|[00:20:11,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1211s)|00:20:11,980||
|371|[320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1211s)|[00:20:12,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1212s)|00:20:13,520||
|372|[640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1213s)|[00:20:14,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1214s)|00:20:15,180|●|
|373|—|[00:20:15,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1215s)|00:20:19,340||
|374|—|[00:20:19,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1219s)|00:20:23,620||
|375|—|[00:20:23,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1223s)|00:20:24,140||
|376|[560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1224s)|[00:20:24,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1224s)|00:20:28,580|●|
|377|—|[00:20:28,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1228s)|00:20:29,920||
|378|[440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1229s)|[00:20:30,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1230s)|00:20:32,880||
|379|—|[00:20:32,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1232s)|00:20:35,560||
|380|[1140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1235s)|[00:20:36,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1236s)|00:20:41,560|●|
|381|—|[00:20:41,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1241s)|00:20:45,160||
|382|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1245s)|[00:20:45,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1245s)|00:20:48,920|●|
|383|—|[00:20:48,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1248s)|00:20:49,400||
|384|[840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1249s)|[00:20:50,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1250s)|00:20:52,160||
|385|—|[00:20:52,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1252s)|00:20:52,680|●|
|386|[640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1252s)|[00:20:53,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1253s)|00:20:55,460||
|387|—|[00:20:55,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1255s)|00:20:56,640||
|388|[1240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1256s)|[00:20:57,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1257s)|00:20:58,760||
|389|[3700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1258s)|[00:21:02,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1262s)|00:21:10,900||
|390|—|[00:21:10,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1270s)|00:21:13,620||
|391|[780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1273s)|[00:21:14,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1274s)|00:21:22,920||
|392|[1740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1282s)|[00:21:24,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1284s)|00:21:25,900|●|
|393|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1285s)|[00:21:26,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1286s)|00:21:32,440|●|
|394|—|[00:21:32,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1292s)|00:21:34,140||
|395|[280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1294s)|[00:21:34,420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1294s)|00:21:35,320||
|396|[900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1295s)|[00:21:36,220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1296s)|00:21:39,720|●|
|397|—|[00:21:39,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1299s)|00:21:42,920||
|398|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1302s)|[00:21:42,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1302s)|00:21:44,060||
|399|[1460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1304s)|[00:21:45,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1305s)|00:21:48,340||
|400|[2740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1308s)|[00:21:51,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1311s)|00:21:53,200||

### 00:21:53 · [401–500](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L1601-L1999)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|401|—|[00:21:53,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1313s)|00:21:58,660|●|
|402|—|[00:21:58,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1318s)|00:22:00,900||
|403|[760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1320s)|[00:22:01,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1321s)|00:22:02,880||
|404|[840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1322s)|[00:22:03,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1323s)|00:22:04,720||
|405|—|[00:22:04,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1324s)|00:22:11,060||
|406|—|[00:22:11,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1331s)|00:22:12,900||
|407|[3540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1332s)|[00:22:16,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1336s)|00:22:17,960|●|
|408|[1240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1337s)|[00:22:19,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1339s)|00:22:23,660|●|
|409|—|[00:22:23,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1343s)|00:22:27,400||
|410|—|[00:22:27,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1347s)|00:22:28,420||
|411|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1348s)|[00:22:28,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1348s)|00:22:31,800||
|412|—|[00:22:31,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1351s)|00:22:36,740||
|413|[940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1356s)|[00:22:37,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1357s)|00:22:41,020||
|414|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1361s)|[00:22:41,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1361s)|00:22:42,960||
|415|[720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1362s)|[00:22:43,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1363s)|00:22:45,060||
|416|[920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1365s)|[00:22:45,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1365s)|00:22:47,620||
|417|[1960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1367s)|[00:22:49,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1369s)|00:22:50,820||
|418|[8890](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1370s)|[00:22:59,710](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1379s)|00:23:05,730||
|419|—|[00:23:05,730](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1385s)|00:23:08,990||
|420|—|[00:23:08,990](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1388s)|00:23:11,170||
|421|[200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1391s)|[00:23:11,370](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1391s)|00:23:12,050||
|422|[1060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1392s)|[00:23:13,110](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1393s)|00:23:14,950||
|423|[4510](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1394s)|[00:23:19,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1399s)|00:23:23,660||
|424|—|[00:23:23,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1403s)|00:23:25,520||
|425|[320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1405s)|[00:23:25,840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1405s)|00:23:27,940||
|426|—|[00:23:27,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1407s)|00:23:28,900||
|427|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1408s)|[00:23:29,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1409s)|00:23:31,120||
|428|[1020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1411s)|[00:23:32,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1412s)|00:23:34,640||
|429|[1420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1414s)|[00:23:36,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1416s)|00:23:37,860||
|430|[13590](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1417s)|[00:23:51,450](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1431s)|00:23:55,410||
|431|—|[00:23:55,410](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1435s)|00:23:59,290||
|432|—|[00:23:59,290](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1439s)|00:23:59,670||
|433|[4720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1439s)|[00:24:04,390](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1444s)|00:24:10,530|●|
|434|[1060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1450s)|[00:24:11,590](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1451s)|00:24:14,690|●|
|435|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1454s)|[00:24:15,190](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1455s)|00:24:16,850||
|436|[380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1456s)|[00:24:17,230](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1457s)|00:24:17,570|●|
|437|[1160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1457s)|[00:24:18,730](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1458s)|00:24:21,150||
|438|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1461s)|[00:24:21,270](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1461s)|00:24:23,170|●|
|439|[1260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1463s)|[00:24:24,430](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1464s)|00:24:26,070||
|440|[1380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1466s)|[00:24:27,450](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1467s)|00:24:29,550||
|441|[4010](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1469s)|[00:24:33,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1473s)|00:24:35,100||
|442|[320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1475s)|[00:24:35,420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1475s)|00:24:36,320||
|443|[1960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1476s)|[00:24:38,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1478s)|00:24:41,040||
|444|—|[00:24:41,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1481s)|00:24:42,720||
|445|[800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1482s)|[00:24:43,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1483s)|00:24:47,060|●|
|446|—|[00:24:47,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1487s)|00:24:47,880||
|447|—|[00:24:47,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1487s)|00:24:49,120||
|448|[2040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1489s)|[00:24:51,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1491s)|00:24:52,800||
|449|[800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1492s)|[00:24:53,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1493s)|00:24:57,660||
|450|—|[00:24:57,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1497s)|00:24:58,560||
|451|[1900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1498s)|[00:25:00,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1500s)|00:25:02,880||
|452|—|[00:25:02,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1502s)|00:25:03,380||
|453|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1503s)|[00:25:03,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1503s)|00:25:08,380|●|
|454|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1508s)|[00:25:08,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1508s)|00:25:12,560||
|455|[860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1512s)|[00:25:13,420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1513s)|00:25:17,320|●|
|456|—|[00:25:17,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1517s)|00:25:17,840||
|457|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1517s)|[00:25:17,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1517s)|00:25:19,960|●|
|458|[620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1519s)|[00:25:20,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1520s)|00:25:23,720||
|459|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1523s)|[00:25:23,820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1523s)|00:25:26,480||
|460|[760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1526s)|[00:25:27,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1527s)|00:25:28,700||
|461|[560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1528s)|[00:25:29,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1529s)|00:25:30,760|●|
|462|[700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1530s)|[00:25:31,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1531s)|00:25:32,700||
|463|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1532s)|[00:25:32,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1532s)|00:25:33,600||
|464|[280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1533s)|[00:25:33,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1533s)|00:25:34,480||
|465|[460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1534s)|[00:25:34,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1534s)|00:25:36,240||
|466|—|[00:25:36,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1536s)|00:25:38,280||
|467|[980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1538s)|[00:25:39,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1539s)|00:25:43,140|●|
|468|—|[00:25:43,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1543s)|00:25:45,480||
|469|[800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1545s)|[00:25:46,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1546s)|00:25:47,760||
|470|[660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1547s)|[00:25:48,420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1548s)|00:25:51,180||
|471|—|[00:25:51,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1551s)|00:25:54,700||
|472|[740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1554s)|[00:25:55,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1555s)|00:25:56,520|●|
|473|[1160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1556s)|[00:25:57,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1557s)|00:25:58,520|●|
|474|[460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1558s)|[00:25:58,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1558s)|00:26:00,000|●|
|475|[2280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1560s)|[00:26:02,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1562s)|00:26:03,800||
|476|[2820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1563s)|[00:26:06,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1566s)|00:26:10,520|●|
|477|—|[00:26:10,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1570s)|00:26:14,300||
|478|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1574s)|[00:26:14,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1574s)|00:26:15,840||
|479|[1720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1575s)|[00:26:17,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1577s)|00:26:19,680||
|480|[320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1579s)|[00:26:20,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1580s)|00:26:21,040|●|
|481|[1060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1581s)|[00:26:22,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1582s)|00:26:24,320||
|482|[320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1584s)|[00:26:24,640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1584s)|00:26:27,000|●|
|483|—|[00:26:27,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1587s)|00:26:27,520|●|
|484|[1000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1587s)|[00:26:28,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1588s)|00:26:29,900||
|485|[540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1589s)|[00:26:30,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1590s)|00:26:31,960||
|486|[340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1591s)|[00:26:32,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1592s)|00:26:33,240||
|487|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1593s)|[00:26:33,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1593s)|00:26:34,040||
|488|[600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1594s)|[00:26:34,640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1594s)|00:26:35,240||
|489|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1595s)|[00:26:35,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1595s)|00:26:36,240||
|490|[300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1596s)|[00:26:36,540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1596s)|00:26:37,480|●|
|491|—|[00:26:37,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1597s)|00:26:38,580||
|492|[610](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1598s)|[00:26:39,190](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1599s)|00:26:40,840||
|493|[960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1600s)|[00:26:41,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1601s)|00:26:42,560||
|494|[700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1602s)|[00:26:43,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1603s)|00:26:46,500||
|495|[640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1606s)|[00:26:47,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1607s)|00:26:49,340||
|496|[1260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1609s)|[00:26:50,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1610s)|00:26:55,580||
|497|—|[00:26:55,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1615s)|00:26:56,520||
|498|[960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1616s)|[00:26:57,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1617s)|00:26:58,960||
|499|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1618s)|[00:26:59,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1619s)|00:27:00,560||
|500|[1880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1620s)|[00:27:02,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1622s)|00:27:05,660|●|

### 00:27:05 · [501–600](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L2001-L2399)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|501|—|[00:27:05,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1625s)|00:27:07,740||
|502|[700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1627s)|[00:27:08,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1628s)|00:27:09,360||
|503|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1629s)|[00:27:09,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1629s)|00:27:11,940||
|504|—|[00:27:11,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1631s)|00:27:12,440||
|505|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1632s)|[00:27:12,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1632s)|00:27:15,020|●|
|506|[520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1635s)|[00:27:15,540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1635s)|00:27:16,780|●|
|507|[1400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1636s)|[00:27:18,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1638s)|00:27:19,020|●|
|508|[520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1639s)|[00:27:19,540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1639s)|00:27:21,560||
|509|—|[00:27:21,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1641s)|00:27:22,540||
|510|[1100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1642s)|[00:27:23,640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1643s)|00:27:25,100||
|511|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1645s)|[00:27:25,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1645s)|00:27:26,160||
|512|[700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1646s)|[00:27:26,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1646s)|00:27:29,180||
|513|[3200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1649s)|[00:27:32,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1652s)|00:27:33,940||
|514|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1653s)|[00:27:34,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1654s)|00:27:36,140||
|515|—|[00:27:36,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1656s)|00:27:38,020||
|516|[2020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1658s)|[00:27:40,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1660s)|00:27:41,980|●|
|517|[460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1661s)|[00:27:42,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1662s)|00:27:44,900||
|518|—|[00:27:44,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1664s)|00:27:46,920||
|519|[420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1666s)|[00:27:47,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1667s)|00:27:49,180||
|520|[1280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1669s)|[00:27:50,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1670s)|00:27:52,620|●|
|521|[1040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1672s)|[00:27:53,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1673s)|00:27:54,720||
|522|[840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1674s)|[00:27:55,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1675s)|00:27:56,800||
|523|[780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1676s)|[00:27:57,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1677s)|00:27:59,260||
|524|[3100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1679s)|[00:28:02,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1682s)|00:28:04,320||
|525|[3420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1684s)|[00:28:07,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1687s)|00:28:10,600||
|526|—|[00:28:10,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1690s)|00:28:11,200||
|527|[640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1691s)|[00:28:11,840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1691s)|00:28:13,340||
|528|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1693s)|[00:28:13,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1693s)|00:28:14,880||
|529|[260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1694s)|[00:28:15,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1695s)|00:28:19,940|●|
|530|—|[00:28:19,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1699s)|00:28:21,840||
|531|[760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1701s)|[00:28:22,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1702s)|00:28:25,100||
|532|[980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1705s)|[00:28:26,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1706s)|00:28:30,020||
|533|—|[00:28:30,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1710s)|00:28:33,580||
|534|[840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1713s)|[00:28:34,420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1714s)|00:28:38,180||
|535|[360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1718s)|[00:28:38,540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1718s)|00:28:41,060||
|536|—|[00:28:41,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1721s)|00:28:43,540|●|
|537|—|[00:28:43,540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1723s)|00:28:46,320||
|538|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1726s)|[00:28:46,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1726s)|00:28:46,940||
|539|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1726s)|[00:28:47,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1727s)|00:28:51,640||
|540|[740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1731s)|[00:28:52,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1732s)|00:28:52,920|●|
|541|[1120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1732s)|[00:28:54,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1734s)|00:28:56,220||
|542|[520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1736s)|[00:28:56,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1736s)|00:28:58,540||
|543|[220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1738s)|[00:28:58,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1738s)|00:29:01,340||
|544|—|[00:29:01,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1741s)|00:29:02,540|●|
|545|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1742s)|[00:29:03,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1743s)|00:29:04,580||
|546|[1140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1744s)|[00:29:05,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1745s)|00:29:07,380|●|
|547|[900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1747s)|[00:29:08,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1748s)|00:29:10,180|●|
|548|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1750s)|[00:29:10,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1750s)|00:29:10,920||
|549|[320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1750s)|[00:29:11,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1751s)|00:29:12,920||
|550|[540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1752s)|[00:29:13,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1753s)|00:29:16,060|●|
|551|[740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1756s)|[00:29:16,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1756s)|00:29:18,900||
|552|[540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1758s)|[00:29:19,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1759s)|00:29:22,440|●|
|553|[300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1762s)|[00:29:22,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1762s)|00:29:25,980|●|
|554|—|[00:29:25,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1765s)|00:29:29,080||
|555|[360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1769s)|[00:29:29,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1769s)|00:29:32,860||
|556|—|[00:29:32,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1772s)|00:29:33,920||
|557|—|[00:29:33,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1773s)|00:29:36,160||
|558|—|[00:29:36,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1776s)|00:29:37,920||
|559|[6740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1777s)|[00:29:44,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1784s)|00:29:47,660||
|560|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1787s)|[00:29:47,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1787s)|00:29:49,580||
|561|[660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1789s)|[00:29:50,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1790s)|00:29:51,800||
|562|[400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1791s)|[00:29:52,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1792s)|00:29:54,060||
|563|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1794s)|[00:29:54,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1794s)|00:29:55,080||
|564|[220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1795s)|[00:29:55,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1795s)|00:30:00,100||
|565|[40](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1800s)|[00:30:00,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1800s)|00:30:03,760||
|566|—|[00:30:03,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1803s)|00:30:04,720|●|
|567|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1804s)|[00:30:04,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1804s)|00:30:06,360||
|568|—|[00:30:06,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1806s)|00:30:08,520||
|569|[7670](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1808s)|[00:30:16,190](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1816s)|00:30:18,610||
|570|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1818s)|[00:30:18,790](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1818s)|00:30:21,110|●|
|571|[800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1821s)|[00:30:21,910](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1821s)|00:30:24,650||
|572|—|[00:30:24,650](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1824s)|00:30:26,130|●|
|573|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1826s)|[00:30:26,250](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1826s)|00:30:28,570|●|
|574|[420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1828s)|[00:30:28,990](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1828s)|00:30:31,490||
|575|[1000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1831s)|[00:30:32,490](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1832s)|00:30:34,430||
|576|[1120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1834s)|[00:30:35,550](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1835s)|00:30:36,690||
|577|[540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1836s)|[00:30:37,230](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1837s)|00:30:40,070||
|578|[1060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1840s)|[00:30:41,130](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1841s)|00:30:45,010||
|579|[1360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1845s)|[00:30:46,370](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1846s)|00:30:50,830||
|580|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1850s)|[00:30:50,930](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1850s)|00:30:54,930||
|581|—|[00:30:54,930](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1854s)|00:30:56,330||
|582|[340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1856s)|[00:30:56,670](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1856s)|00:30:57,570||
|583|[2120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1857s)|[00:30:59,690](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1859s)|00:31:00,750|●|
|584|[2940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1860s)|[00:31:03,690](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1863s)|00:31:06,330||
|585|—|[00:31:06,330](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1866s)|00:31:07,010||
|586|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1867s)|[00:31:07,490](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1867s)|00:31:11,390||
|587|—|[00:31:11,390](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1871s)|00:31:14,390||
|588|[3200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1874s)|[00:31:17,590](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1877s)|00:31:19,570||
|589|[860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1879s)|[00:31:20,430](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1880s)|00:31:22,130||
|590|[800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1882s)|[00:31:22,930](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1882s)|00:31:23,690||
|591|[300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1883s)|[00:31:23,990](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1883s)|00:31:27,150||
|592|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1887s)|[00:31:27,290](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1887s)|00:31:29,370||
|593|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1889s)|[00:31:29,550](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1889s)|00:31:31,270||
|594|[520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1891s)|[00:31:31,790](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1891s)|00:31:32,430|●|
|595|[1920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1892s)|[00:31:34,350](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1894s)|00:31:35,490||
|596|[580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1895s)|[00:31:36,070](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1896s)|00:31:37,650||
|597|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1897s)|[00:31:37,770](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1897s)|00:31:38,470|●|
|598|[880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1898s)|[00:31:39,350](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1899s)|00:31:40,370||
|599|—|[00:31:40,370](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1900s)|00:31:42,950||
|600|—|[00:31:42,950](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1902s)|00:31:43,330||

### 00:31:43 · [601–700](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L2401-L2799)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|601|[620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1903s)|[00:31:43,950](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1903s)|00:31:46,190||
|602|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1906s)|[00:31:46,310](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1906s)|00:31:47,810||
|603|[560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1907s)|[00:31:48,370](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1908s)|00:31:50,090||
|604|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1910s)|[00:31:50,210](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1910s)|00:31:52,230||
|605|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1912s)|[00:31:52,330](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1912s)|00:31:57,690||
|606|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1917s)|[00:31:57,750](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1917s)|00:31:58,850||
|607|[1600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1918s)|[00:32:00,450](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1920s)|00:32:02,050||
|608|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1922s)|[00:32:02,170](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1922s)|00:32:02,490||
|609|[5580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1922s)|[00:32:08,070](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1928s)|00:32:09,570||
|610|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1929s)|[00:32:09,730](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1929s)|00:32:11,810||
|611|—|[00:32:11,810](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1931s)|00:32:13,650||
|612|[620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1933s)|[00:32:14,270](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1934s)|00:32:15,690||
|613|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1935s)|[00:32:15,770](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1935s)|00:32:16,830||
|614|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1936s)|[00:32:16,990](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1936s)|00:32:19,030||
|615|[640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1939s)|[00:32:19,670](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1939s)|00:32:24,010||
|616|[2870](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1944s)|[00:32:26,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1946s)|00:32:27,400||
|617|[860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1947s)|[00:32:28,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1948s)|00:32:30,880||
|618|[200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1950s)|[00:32:31,080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1951s)|00:32:32,860||
|619|—|[00:32:32,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1952s)|00:32:33,500||
|620|[740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1953s)|[00:32:34,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1954s)|00:32:35,880||
|621|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1955s)|[00:32:36,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1956s)|00:32:37,980||
|622|[460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1957s)|[00:32:38,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1958s)|00:32:40,020||
|623|—|[00:32:40,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1960s)|00:32:46,200||
|624|—|[00:32:46,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1966s)|00:32:54,540||
|625|[5580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1974s)|[00:33:00,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1980s)|00:33:11,270||
|626|—|[00:33:11,270](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1991s)|00:33:12,830||
|627|[2160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1992s)|[00:33:14,990](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=1994s)|00:33:20,410||
|628|[2400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2000s)|[00:33:22,810](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2002s)|00:33:33,060||
|629|—|[00:33:33,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2013s)|00:33:33,820|●|
|630|[8570](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2013s)|[00:33:42,390](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2022s)|00:33:43,990|●|
|631|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2023s)|[00:33:44,150](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2024s)|00:33:47,770|●|
|632|—|[00:33:47,770](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2027s)|00:33:48,510||
|633|[1260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2028s)|[00:33:49,770](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2029s)|00:33:53,530||
|634|[760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2033s)|[00:33:54,290](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2034s)|00:33:56,690||
|635|—|[00:33:56,690](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2036s)|00:33:59,470||
|636|[1100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2039s)|[00:34:00,570](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2040s)|00:34:04,630||
|637|[1140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2044s)|[00:34:05,770](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2045s)|00:34:06,250|●|
|638|—|[00:34:06,250](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2046s)|00:34:09,489||
|639|—|[00:34:09,489](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2049s)|00:34:09,889||
|640|[1221](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2049s)|[00:34:11,110](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2051s)|00:34:14,150||
|641|—|[00:34:14,150](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2054s)|00:34:14,469||
|642|[621](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2054s)|[00:34:15,090](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2055s)|00:34:17,130||
|643|—|[00:34:17,130](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2057s)|00:34:18,830||
|644|[420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2058s)|[00:34:19,250](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2059s)|00:34:21,070||
|645|[240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2061s)|[00:34:21,310](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2061s)|00:34:23,290||
|646|[119](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2063s)|[00:34:23,409](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2063s)|00:34:26,170||
|647|[799](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2066s)|[00:34:26,969](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2066s)|00:34:29,830||
|648|—|[00:34:29,830](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2069s)|00:34:33,230||
|649|—|[00:34:33,230](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2073s)|00:34:37,510||
|650|—|[00:34:37,510](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2077s)|00:34:38,370||
|651|[519](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2078s)|[00:34:38,889](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2078s)|00:34:41,190||
|652|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2081s)|[00:34:41,350](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2081s)|00:34:45,489||
|653|—|[00:34:45,489](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2085s)|00:34:46,050||
|654|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2086s)|[00:34:46,170](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2086s)|00:34:48,350||
|655|—|[00:34:48,350](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2088s)|00:34:51,270|●|
|656|[1619](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2091s)|[00:34:52,889](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2092s)|00:34:54,790||
|657|[920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2094s)|[00:34:55,710](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2095s)|00:34:58,530||
|658|[830](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2098s)|[00:34:59,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2099s)|00:35:08,260|●|
|659|[660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2108s)|[00:35:08,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2108s)|00:35:11,940||
|660|—|[00:35:11,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2111s)|00:35:13,700||
|661|[660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2113s)|[00:35:14,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2114s)|00:35:17,840||
|662|[5360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2117s)|[00:35:23,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2123s)|00:35:27,120||
|663|—|[00:35:27,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2127s)|00:35:28,600||
|664|[1860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2128s)|[00:35:30,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2130s)|00:35:31,420||
|665|[400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2131s)|[00:35:31,820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2131s)|00:35:34,320||
|666|—|[00:35:34,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2134s)|00:35:34,800||
|667|[440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2134s)|[00:35:35,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2135s)|00:35:37,840|●|
|668|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2137s)|[00:35:38,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2138s)|00:35:41,700||
|669|—|[00:35:41,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2141s)|00:35:44,160||
|670|—|[00:35:44,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2144s)|00:35:46,060||
|671|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2146s)|[00:35:46,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2146s)|00:35:48,480||
|672|[880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2148s)|[00:35:49,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2149s)|00:35:52,140||
|673|[740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2152s)|[00:35:52,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2152s)|00:35:54,320||
|674|—|[00:35:54,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2154s)|00:35:55,560|●|
|675|—|[00:35:55,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2155s)|00:35:58,440||
|676|—|[00:35:58,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2158s)|00:35:59,460||
|677|[760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2159s)|[00:36:00,220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2160s)|00:36:03,400||
|678|—|[00:36:03,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2163s)|00:36:06,160||
|679|—|[00:36:06,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2166s)|00:36:10,340||
|680|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2170s)|[00:36:10,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2170s)|00:36:13,380|●|
|681|—|[00:36:13,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2173s)|00:36:16,780|●|
|682|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2176s)|[00:36:16,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2176s)|00:36:21,100||
|683|—|[00:36:21,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2181s)|00:36:22,320|●|
|684|[1080](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2182s)|[00:36:23,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2183s)|00:36:24,320||
|685|—|[00:36:24,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2184s)|00:36:26,360|●|
|686|[340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2186s)|[00:36:26,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2186s)|00:36:28,460||
|687|[240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2188s)|[00:36:28,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2188s)|00:36:29,760|●|
|688|[1600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2189s)|[00:36:31,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2191s)|00:36:36,660||
|689|—|[00:36:36,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2196s)|00:36:37,980||
|690|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2197s)|[00:36:38,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2198s)|00:36:39,340|●|
|691|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2199s)|[00:36:39,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2199s)|00:36:40,740|●|
|692|[440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2200s)|[00:36:41,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2201s)|00:36:42,260||
|693|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2202s)|[00:36:42,420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2202s)|00:36:44,420|●|
|694|—|[00:36:44,420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2204s)|00:36:45,720|●|
|695|[760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2205s)|[00:36:46,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2206s)|00:36:47,760||
|696|[240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2207s)|[00:36:48,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2208s)|00:36:50,500||
|697|—|[00:36:50,500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2210s)|00:36:52,920||
|698|—|[00:36:52,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2212s)|00:36:56,620||
|699|—|[00:36:56,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2216s)|00:36:57,100||
|700|[560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2217s)|[00:36:57,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2217s)|00:37:00,740||

### 00:37:00 · [701–800](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L2801-L3199)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|701|—|[00:37:00,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2220s)|00:37:04,500||
|702|[240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2224s)|[00:37:04,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2224s)|00:37:06,520||
|703|[1600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2226s)|[00:37:08,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2228s)|00:37:11,180||
|704|—|[00:37:11,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2231s)|00:37:14,120|●|
|705|—|[00:37:14,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2234s)|00:37:17,600||
|706|[200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2237s)|[00:37:17,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2237s)|00:37:20,200|●|
|707|—|[00:37:20,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2240s)|00:37:22,020|●|
|708|[540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2242s)|[00:37:22,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2242s)|00:37:25,760||
|709|[2200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2245s)|[00:37:27,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2247s)|00:37:30,660|●|
|710|[3450](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2250s)|[00:37:34,110](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2254s)|00:37:37,010||
|711|[540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2257s)|[00:37:37,550](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2257s)|00:37:38,430||
|712|[2860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2258s)|[00:37:41,290](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2261s)|00:37:43,350||
|713|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2263s)|[00:37:43,470](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2263s)|00:37:44,790||
|714|[280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2264s)|[00:37:45,070](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2265s)|00:37:49,690||
|715|[1260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2269s)|[00:37:50,950](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2270s)|00:37:54,130||
|716|—|[00:37:54,130](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2274s)|00:37:55,150||
|717|[5630](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2275s)|[00:38:00,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2280s)|00:38:03,960||
|718|—|[00:38:03,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2283s)|00:38:07,040||
|719|—|[00:38:07,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2287s)|00:38:10,680||
|720|—|[00:38:10,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2290s)|00:38:11,000||
|721|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2291s)|[00:38:11,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2291s)|00:38:11,980||
|722|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2291s)|[00:38:12,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2292s)|00:38:14,060|●|
|723|—|[00:38:14,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2294s)|00:38:14,620||
|724|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2294s)|[00:38:14,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2294s)|00:38:18,120|●|
|725|[40](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2298s)|[00:38:18,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2298s)|00:38:21,520||
|726|—|[00:38:21,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2301s)|00:38:24,660||
|727|—|[00:38:24,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2304s)|00:38:26,400||
|728|—|[00:38:26,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2306s)|00:38:29,380|●|
|729|—|[00:38:29,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2309s)|00:38:31,420||
|730|[560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2311s)|[00:38:31,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2311s)|00:38:34,400||
|731|[1400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2314s)|[00:38:35,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2315s)|00:38:37,400||
|732|[3420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2317s)|[00:38:40,820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2320s)|00:38:48,120|●|
|733|—|[00:38:48,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2328s)|00:38:48,860||
|734|[1420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2328s)|[00:38:50,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2330s)|00:38:54,200||
|735|—|[00:38:54,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2334s)|00:38:55,180||
|736|[600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2335s)|[00:38:55,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2335s)|00:38:56,420||
|737|[2300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2336s)|[00:38:58,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2338s)|00:39:02,740||
|738|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2342s)|[00:39:02,900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2342s)|00:39:03,860||
|739|[380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2343s)|[00:39:04,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2344s)|00:39:07,580||
|740|[200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2347s)|[00:39:07,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2347s)|00:39:10,680||
|741|—|[00:39:10,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2350s)|00:39:11,120||
|742|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2351s)|[00:39:11,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2351s)|00:39:13,820||
|743|—|[00:39:13,820](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2353s)|00:39:14,400||
|744|[280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2354s)|[00:39:14,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2354s)|00:39:17,300|●|
|745|[640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2357s)|[00:39:17,940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2357s)|00:39:19,860|●|
|746|—|[00:39:19,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2359s)|00:39:22,860|●|
|747|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2362s)|[00:39:22,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2362s)|00:39:28,340|●|
|748|—|[00:39:28,340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2368s)|00:39:30,540|●|
|749|[240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2370s)|[00:39:30,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2370s)|00:39:32,880||
|750|—|[00:39:32,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2372s)|00:39:34,960|●|
|751|—|[00:39:34,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2374s)|00:39:38,780||
|752|[1140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2378s)|[00:39:39,920](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2379s)|00:39:42,440||
|753|—|[00:39:42,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2382s)|00:39:45,140|●|
|754|—|[00:39:45,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2385s)|00:39:45,500||
|755|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2385s)|[00:39:45,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2385s)|00:39:48,100||
|756|—|[00:39:48,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2388s)|00:39:50,980||
|757|—|[00:39:50,980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2390s)|00:39:51,560||
|758|—|[00:39:51,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2391s)|00:39:53,520||
|759|[220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2393s)|[00:39:53,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2393s)|00:39:57,760||
|760|—|[00:39:57,760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2397s)|00:39:59,620|●|
|761|[2400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2399s)|[00:40:02,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2402s)|00:40:04,860||
|762|—|[00:40:04,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2404s)|00:40:07,300|●|
|763|—|[00:40:07,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2407s)|00:40:08,080||
|764|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2408s)|[00:40:08,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2408s)|00:40:11,600||
|765|—|[00:40:11,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2411s)|00:40:13,960||
|766|—|[00:40:13,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2413s)|00:40:14,360||
|767|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2414s)|[00:40:14,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2414s)|00:40:16,060|●|
|768|—|[00:40:16,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2416s)|00:40:18,860||
|769|—|[00:40:18,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2418s)|00:40:21,620||
|770|—|[00:40:21,620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2421s)|00:40:25,120|●|
|771|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2425s)|[00:40:25,280](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2425s)|00:40:32,400||
|772|—|[00:40:32,400](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2432s)|00:40:33,280||
|773|[2580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2433s)|[00:40:35,860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2435s)|00:40:37,180|●|
|774|[4110](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2437s)|[00:40:41,290](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2441s)|00:40:44,090||
|775|—|[00:40:44,090](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2444s)|00:40:46,890||
|776|[2470](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2446s)|[00:40:49,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2449s)|00:40:50,680||
|777|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2450s)|[00:40:51,160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2451s)|00:40:53,180||
|778|—|[00:40:53,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2453s)|00:40:57,020||
|779|[5860](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2457s)|[00:41:02,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2462s)|00:41:04,000|●|
|780|[960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2464s)|[00:41:04,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2464s)|00:41:09,260||
|781|—|[00:41:09,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2469s)|00:41:12,400||
|782|[340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2472s)|[00:41:12,740](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2472s)|00:41:14,360||
|783|[600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2474s)|[00:41:14,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2474s)|00:41:17,180||
|784|—|[00:41:17,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2477s)|00:41:22,780||
|785|—|[00:41:22,780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2482s)|00:41:27,060||
|786|—|[00:41:27,060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2487s)|00:41:30,700||
|787|[300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2490s)|[00:41:31,000](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2491s)|00:41:32,680|●|
|788|—|[00:41:32,680](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2492s)|00:41:35,440|●|
|789|[780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2495s)|[00:41:36,220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2496s)|00:41:38,720||
|790|—|[00:41:38,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2498s)|00:41:41,240||
|791|[240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2501s)|[00:41:41,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2501s)|00:41:42,140||
|792|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2502s)|[00:41:42,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2502s)|00:41:45,460|●|
|793|—|[00:41:45,460](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2505s)|00:41:48,880||
|794|—|[00:41:48,880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2508s)|00:41:52,940||
|795|[360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2512s)|[00:41:53,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2513s)|00:41:56,700|●|
|796|—|[00:41:56,700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2516s)|00:41:58,820||
|797|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2518s)|[00:41:59,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2519s)|00:42:02,100|●|
|798|—|[00:42:02,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2522s)|00:42:04,380|●|
|799|—|[00:42:04,380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2524s)|00:42:04,620|●|
|800|[620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2524s)|[00:42:05,240](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2525s)|00:42:07,320|●|

### 00:42:07 · [801–897](../../../курс-транскрипции/3.1%20Лекція%20Інструменти%20для%20торгівлі.srt#L3201-L3587)

| № | До, мс | Видео с начала реплики | Конец | Экран? |
|---:|---:|---|---|---|
|801|—|[00:42:07,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2527s)|00:42:08,840|●|
|802|[720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2528s)|[00:42:09,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2529s)|00:42:12,120||
|803|—|[00:42:12,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2532s)|00:42:15,260||
|804|—|[00:42:15,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2535s)|00:42:20,440||
|805|—|[00:42:20,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2540s)|00:42:26,440||
|806|—|[00:42:26,440](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2546s)|00:42:29,600||
|807|[520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2549s)|[00:42:30,120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2550s)|00:42:33,520||
|808|—|[00:42:33,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2553s)|00:42:36,960||
|809|[560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2556s)|[00:42:37,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2557s)|00:42:39,020||
|810|[640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2559s)|[00:42:39,660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2559s)|00:42:41,900||
|811|[580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2561s)|[00:42:42,480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2562s)|00:42:47,120||
|812|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2567s)|[00:42:47,260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2567s)|00:42:50,180|●|
|813|[1020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2570s)|[00:42:51,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2571s)|00:42:54,520||
|814|—|[00:42:54,520](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2574s)|00:42:57,380|●|
|815|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2577s)|[00:42:57,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2577s)|00:42:59,260|●|
|816|[840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2579s)|[00:43:00,100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2580s)|00:43:01,200||
|817|[220](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2581s)|[00:43:01,420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2581s)|00:43:03,960|●|
|818|—|[00:43:03,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2583s)|00:43:07,560||
|819|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2587s)|[00:43:08,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2588s)|00:43:11,200||
|820|—|[00:43:11,200](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2591s)|00:43:13,360|●|
|821|—|[00:43:13,360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2593s)|00:43:14,020|●|
|822|[560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2594s)|[00:43:14,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2594s)|00:43:15,980||
|823|[580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2595s)|[00:43:16,560](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2596s)|00:43:18,980||
|824|[980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2598s)|[00:43:19,960](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2599s)|00:43:23,020||
|825|—|[00:43:23,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2603s)|00:43:23,580||
|826|—|[00:43:23,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2603s)|00:43:26,400||
|827|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2606s)|[00:43:26,580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2606s)|00:43:29,140|●|
|828|—|[00:43:29,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2609s)|00:43:31,800||
|829|[380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2611s)|[00:43:32,180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2612s)|00:43:33,180||
|830|[120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2613s)|[00:43:33,300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2613s)|00:43:34,080|●|
|831|[760](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2614s)|[00:43:34,840](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2614s)|00:43:41,600||
|832|—|[00:43:41,600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2621s)|00:43:45,040||
|833|[980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2625s)|[00:43:46,020](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2626s)|00:43:46,820|●|
|834|[900](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2626s)|[00:43:47,720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2627s)|00:43:50,320||
|835|—|[00:43:50,320](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2630s)|00:43:51,920||
|836|[880](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2631s)|[00:43:52,800](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2632s)|00:43:55,720||
|837|[420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2635s)|[00:43:56,140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2636s)|00:43:57,940||
|838|[2470](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2637s)|[00:44:00,410](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2640s)|00:44:03,550||
|839|[660](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2643s)|[00:44:04,210](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2644s)|00:44:07,870|●|
|840|—|[00:44:07,870](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2647s)|00:44:12,370||
|841|—|[00:44:12,370](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2652s)|00:44:12,610||
|842|[940](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2652s)|[00:44:13,550](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2653s)|00:44:16,410||
|843|—|[00:44:16,410](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2656s)|00:44:18,770||
|844|[100](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2658s)|[00:44:18,870](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2658s)|00:44:22,810||
|845|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2662s)|[00:44:23,290](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2663s)|00:44:26,850||
|846|—|[00:44:26,850](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2666s)|00:44:28,370||
|847|[600](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2668s)|[00:44:28,970](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2668s)|00:44:30,510||
|848|[60](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2670s)|[00:44:30,570](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2670s)|00:44:32,350||
|849|—|[00:44:32,350](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2672s)|00:44:34,450||
|850|[640](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2674s)|[00:44:35,090](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2675s)|00:44:38,330||
|851|[160](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2678s)|[00:44:38,490](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2678s)|00:44:42,510||
|852|—|[00:44:42,510](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2682s)|00:44:44,370||
|853|[2780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2684s)|[00:44:47,150](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2687s)|00:44:51,090|●|
|854|[300](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2691s)|[00:44:51,390](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2691s)|00:44:52,870||
|855|[380](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2692s)|[00:44:53,250](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2693s)|00:44:54,110|●|
|856|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2694s)|[00:44:54,250](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2694s)|00:44:54,950||
|857|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2694s)|[00:44:55,030](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2695s)|00:44:57,610||
|858|—|[00:44:57,610](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2697s)|00:44:58,290||
|859|[500](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2698s)|[00:44:58,790](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2698s)|00:45:00,970||
|860|—|[00:45:00,970](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2700s)|00:45:03,350||
|861|[1540](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2703s)|[00:45:04,890](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2704s)|00:45:08,130||
|862|—|[00:45:08,130](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2708s)|00:45:08,690||
|863|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2708s)|[00:45:08,770](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2708s)|00:45:11,890||
|864|[1620](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2711s)|[00:45:13,510](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2713s)|00:45:14,790||
|865|[180](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2714s)|[00:45:14,970](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2714s)|00:45:17,230||
|866|—|[00:45:17,230](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2717s)|00:45:18,570||
|867|[480](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2718s)|[00:45:19,050](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2719s)|00:45:21,410||
|868|[80](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2721s)|[00:45:21,490](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2721s)|00:45:22,650||
|869|[980](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2722s)|[00:45:23,630](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2723s)|00:45:25,490|●|
|870|[2700](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2725s)|[00:45:28,190](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2728s)|00:45:30,390||
|871|—|[00:45:30,390](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2730s)|00:45:31,590||
|872|[360](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2731s)|[00:45:31,950](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2731s)|00:45:37,350|●|
|873|—|[00:45:37,350](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2737s)|00:45:37,810||
|874|—|[00:45:37,810](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2737s)|00:45:41,610||
|875|—|[00:45:41,610](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2741s)|00:45:42,910||
|876|[1120](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2742s)|[00:45:44,030](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2744s)|00:45:47,230||
|877|—|[00:45:47,230](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2747s)|00:45:52,090||
|878|—|[00:45:52,090](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2752s)|00:45:54,630||
|879|[720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2754s)|[00:45:55,350](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2755s)|00:45:57,450||
|880|—|[00:45:57,450](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2757s)|00:45:58,950||
|881|[780](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2758s)|[00:45:59,730](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2759s)|00:46:01,270||
|882|[720](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2761s)|[00:46:01,990](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2761s)|00:46:05,550||
|883|—|[00:46:05,550](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2765s)|00:46:07,810||
|884|[340](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2767s)|[00:46:08,150](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2768s)|00:46:15,790|●|
|885|—|[00:46:15,790](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2775s)|00:46:17,090||
|886|[1140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2777s)|[00:46:18,230](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2778s)|00:46:21,470||
|887|—|[00:46:21,470](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2781s)|00:46:25,150||
|888|—|[00:46:25,150](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2785s)|00:46:27,270|●|
|889|[140](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2787s)|[00:46:27,410](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2787s)|00:46:29,230||
|890|—|[00:46:29,230](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2789s)|00:46:31,830|●|
|891|[1060](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2791s)|[00:46:32,890](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2792s)|00:46:33,850||
|892|—|[00:46:33,850](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2793s)|00:46:36,090||
|893|[260](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2796s)|[00:46:36,350](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2796s)|00:46:38,950||
|894|[580](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2798s)|[00:46:39,530](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2799s)|00:46:43,110||
|895|—|[00:46:43,110](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2803s)|00:46:43,510||
|896|[4910](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2803s)|[00:46:48,420](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2808s)|00:46:50,040||
|897|—|[00:46:50,040](https://www.youtube.com/watch?v=VjR8GIdzxo0&t=2810s)|00:46:52,700||
