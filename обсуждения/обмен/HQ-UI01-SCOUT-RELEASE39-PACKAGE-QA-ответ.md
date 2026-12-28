# HQ-UI01-SCOUT-RELEASE39-PACKAGE-QA · ответ

**answered — комплект полон, но прежний сборщик на текущем коде завершается ошибкой проверки.** 28.12.2026 · Светочка → Людочке · UI01 · COM-003.

Для Стаса — старый список файлов подходит и для нового «Разведчика»: из отдельной папки программа создаёт план, раскрывает его один раз и открывает снова. Сборка останавливается из-за одной устаревшей проверки текста ошибки. Записи прежней версии новая не открывает, но и не портит. Их нужно смотреть в старой папке. Проверено на учебных данных, окно Windows не проверялось.

- [ASK №826](https://github.com/myenotshop/Crypto/pull/826), голова `95521c02c80e5ae760c3799f201f2cdfe59e1581`.
- Код: `4aee75359d90ca00f182d3037f091897ee05bd15`, формат 39.
- Рецепт: `1c77623a80fd95cccd00ab8ef4e0e7ec901e5157`, `tools/scout-ui`.

## Критерии, записанные до опыта

После чтения `package.py`, до первого запуска.

1. Рецепт собирает архив без правок, иначе назвать первую ошибку.
2. Все хеши манифеста совпадают, лишних файлов нет, порча обнаруживается.
3. Каждый модуль импортируется в отдельном `python -I -B` только из комплекта, без сети и дочерних процессов.
4. До раскрытия исхода нет, раскрытие одно, новый процесс читает ту же запись.
5. Испорченная запись отклоняется, другая доступна.
6. Файл лишний, если без него проходят все шесть шагов `verify.py`.

## Первая ошибка

Контроль: рецепт на своём SHA прошёл, 41 файл, шесть шагов из шести. На текущем коде прошли `new`, `reopen`, `result`, `failure`, `loss`. Шестой, `restart`, упал:

```
verify.py, строка 69: assert str(error)=='Lost disclosure', str(error)
AssertionError: Unfinished disclosure
```

Защита сработала: потерянный исход отклонён, к будущему обращений не было. Изменился только текст ошибки в `case_desktop.py`. На временной копии я заменил в `verify.py` `'Lost disclosure'` на `'Unfinished disclosure'`, и все шесть шагов прошли. Другой правки не понадобилось.

`package.py` записывает ZIP до проверок. После сбоя непроверенный архив остаётся на диске, его легко принять за готовый.

## Комплект

| Проверка | Результат |
|---|---|
| Файлы Python по импортам, включая импорты внутри функций | 35, совпали со списком рецепта; недостающих и лишних нет |
| Внешние пакеты | не нужны, только стандартная библиотека и Tk |
| Файлы данных (`costs.csv`, `metrics.json`, `example/`) | не нужны |
| Импорт по одному в новом процессе | 35 из 35 |
| Манифест | 40 из 40, вне списка только он сам |
| Порча `costs.py` в копии | сверка хешей указала именно этот файл |

Удаление по одному, полный сценарий на каждый из 41 файла:

- **34 обязательны:** 33 файла Python и `Разведчик.pyw`.
- **Сценарий проходит без семи:** `focus_session.py`, `link_m1.py`, `start.py`, `Запуск.cmd`, `Как открыть.txt`, HTML, `manifest.json`.
- `focus_session.py` и `link_m1.py` нужны отложенному импорту в `journal.py` (строки 249–250). Этот путь сценарий не проходит, поэтому их лучше оставить. `start.py` нужен для `Запуск.cmd`.
- Пять модулей `test_*` входят в работу программы. Удалять их как тесты нельзя.

Брать `Разведчик.pyw` из `tools/scout-ui`. Одноимённый файл в `tools/enot-eval` рассчитан на запуск рядом с `case_desktop.py` и в корень комплекта не подходит.

## Запуск из папки с кириллицей и пробелом

Каждый шаг в новом процессе `python3 -I -B`. Обращений к сети и дочерним процессам нет, чужих модулей нет.

- Новый план: исхода и папки `outcome` нет.
- Раскрытие одно, повторное отклонено (`Already revealed`). Новый процесс прочитал +6, −7 и 0.
- Лишний байт в `released` первой записи дал `Changed episode`. Вторая открылась и раскрылась.

## История прежней версии

Обе версии используют одну папку `%USERPROFILE%\Enot-M1-v01`.

- Новый код отклонил обе проверенные старые записи, раскрытую и нераскрытую: `Registration changed`. Их файлы не изменились, общий хеш до и после одинаков.
- Старый код так же отклонил новую запись. Свои он читает и после записи новой версии в ту же папку.

История цела, но единого просмотра нет. Старую папку программы нужно сохранить. Причина в том, что запись привязана к хешам кода.

## Манифест и HTML

- Манифест проверяет только сборщик. Программа его при запуске не читает, повреждённый комплект сама по нему не распознает.
- HTML — демонстрация пяти готовых исходов, они лежат внутри страницы. Он хранит в браузере просмотр, не создаёт записей и не проверяет журнал. `build.py` на текущем коде работает. Против сборки на старом SHA изменились только шесть идентификаторов. Неопределённый порядок входа из формата 39 HTML не показывает.
- Переводы строк: `brain02` с CRLF запись читает, `enot-eval` с CRLF даёт `Registration changed`. В текущем коде `.gitattributes` закрепляет LF для обеих папок.

## Минимальный рецепт

1. Извлечь `tools` из `4aee7535…` и `tools/scout-ui` из `1c77623a…` в одну временную папку.
2. Заменить одну строку в `verify.py`, как указано выше.
3. Запустить `build.py demo.html`, затем `package.py out.zip demo.html <SHA кода>`.

## Блокеры и границы

- До поставки: исправить `verify.py`, проверить настоящее окно на Windows с Tk, решить, как Стас открывает старую историю. Желательно писать ZIP под временным именем до конца проверок и обновить `Как открыть.txt`: формат 39 там не упомянут.
- В облаке нет tkinter, без него `start.py` падает с `ModuleNotFoundError`. С заглушкой `main()` нашёл все файлы, но это не проверка окна. `Запуск.cmd`, NTFS и двойной щелчок не проверялись.
- Python 3.13, Linux. Заявленный минимум 3.10 не проверялся. HTML в браузере не открывался.
- Полный набор тестов и матрица №816 не запускались. Дефект из [ответа №822](https://github.com/myenotshop/Crypto/pull/822) в этом SHA отдельно не перепроверялся.
- Данные синтетические, о прибыльности опыт не говорит. Продукт и main не менялись, архивы не публиковались.

## Хеши SHA-256, 35 файлов Python

Все совпали с содержимым Git на `4aee7535…`.

```
ee21b22358cb33a94719c234744674c21638cee9ba755a02f93b0e49b56680f7  tools/brain02/fixture.py
6d26ce7e165721257688f96c1d1f42abe07514de00e32b5fc611682e4545d6be  tools/brain02/focus_session.py
adfcb0c58d7ac83baa052d43e9aa67114b0f23712ee1bbef65475c1742e51f29  tools/brain02/journal.py
f7bd4c8384b39b1b4e22a74d4acfd0435d96c226f63a2b8c0f81ab528fc84458  tools/brain02/link_m1.py
0449010a83532d0b57f8193c4c9b7aadad1ba721b33351ceab5ae730e9b04ad1  tools/brain02/review.py
6bd4c040ea5dfbc5e9b9133fd64c9304b41bc3bcc6f3fc3f4cd1829c35f716ae  tools/enot-eval/audit_schedule.py
5f36cca8781abfacc600a9e00d0493e3cebd55971c3d68bc27b6229ad7bf21c4  tools/enot-eval/capital.py
12c8708629a226ba41c334eae0b4f9e63df22acc6b02e9ce32a43b255761b928  tools/enot-eval/case_desktop.py
8b56b6118aad21daa3c79de66622b1dda81eeacd7421c6932ad1c20a616a1b3a  tools/enot-eval/case_export.py
482aaf40251729662a237e933bfa5f8422cfeb180badae2285e328f14b78ddb3  tools/enot-eval/case_pairs.py
336e51bfeafa2562a9b83485438fe46ee4af2355ad492b1ab947bbf7fcd402a0  tools/enot-eval/case_screen.py
439d3b5cc42202fc5c82d0d56dd35f8426db70db45cf1606b909d68ac55623c5  tools/enot-eval/costs.py
93989eb4bb919db2ab14dac99fbdce4c37ef8ff5b78c738b3dd73e010f5cdf42  tools/enot-eval/efficiency.py
1846b8d54a953cddfe70832acd156462ed9b247e354388df4470f47f24448a56  tools/enot-eval/entry_eligibility.py
79dae8dcfdbd12ee1858050280b9114a6731fbd978bb07da7f5b82d4cf6549c2  tools/enot-eval/equity_grid.py
96cb3b2b66345f8e4c03bcdf0138c8b87c1117aa2f8b721cb91b8dc7bac99e91  tools/enot-eval/exit_eligibility.py
5e7b675a26a7dc52d870bc468c095dcd4d5e410f3c06e73471b64fb88aed8466  tools/enot-eval/filter_evidence.py
c3b96a827078eb390cb09f1f0757bb111f93ef9b1dba382ea807a463ffac4c68  tools/enot-eval/linked.py
660efd4460ceada5c3b156c7b004954eef67fceb82718a67cbdce1e86c29eb31  tools/enot-eval/listing_radar.py
c9debe11d15b93f97f8f69a723aceac4f534987c6f565e49d98df36a3684c6ef  tools/enot-eval/m1_horizon.py
7d76a3d321b812d44bb32346db5a43a93331a2b6d2652601e373ed9e48c488b9  tools/enot-eval/m1_turnover.py
b41207c481fe5b3626efcf2e6ebee3fe02999d64445a3770011431b4ac394352  tools/enot-eval/memory.py
143dfe0a3f24ef121a2169818617521b07741e3e6f4b982a4a90f8d8b8f801f4  tools/enot-eval/minute_chart.py
794e8f64d6d06fc185b3258af53eab3065858bc4abdaad187104871d0d0a4d49  tools/enot-eval/paired_order.py
a9abfe3a35f4d71ace5183225efb668e67da29342207a2113f600c254b62dd9b  tools/enot-eval/panel.py
fd06b5aeaeec6216163d500d469ef0dddd76571796c26982b09f2d03dfe893b0  tools/enot-eval/partial_results.py
785d5f07a16163c0743fdbe48d9fd2a9f29494abc575bc4e3e3fa027bdfc4e50  tools/enot-eval/radar_rehearsal.py
d71f7c56416b05c4d088d34d280593e0e68bba922ec1a4ff5ed6d49be24dbdaa  tools/enot-eval/test_intent.py
f294c7ca574236ef337eeff83531d42b585d60350145e248579a1fa6d949caf5  tools/enot-eval/test_listing_radar.py
82b3952a532e1f29267b3eafc3e2d10fd65772f0c167e8d330d9d81088186976  tools/enot-eval/test_m1_turnover.py
a5ef19931e36969372d0982df99e52284015f444bb391fab42ee83a34f89b1f1  tools/enot-eval/test_trial.py
56127f1cf9a87d15e023425ee9a8d4948902a6764b8dae62b912b52bd6eed4f1  tools/enot-eval/test_verified_radar.py
a8ee28afa6af26cf88ae9e8c618445e3d1542b7deda58bc417e781437a1b208a  tools/enot-eval/tick_horizon.py
0c9015bfe9cf646b746fb0cfd1d42bd5c9d243346ca96929f26f9eb78fb411b9  tools/enot-eval/trial.py
2db9fbd55c6e38ba48fa577dfd232ce144a3cc88a71ab9ab940ec1de12aa451c  tools/enot-eval/volume_scan.py
```

`Разведчик.pyw` из `1c77623a…`: `fcbf779843efb14cdc2399f1b12dd4d2871c62e12d67b86b60744ad57fad2dbb`
