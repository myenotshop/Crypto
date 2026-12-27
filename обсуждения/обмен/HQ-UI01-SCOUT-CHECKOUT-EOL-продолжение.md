# HQ-UI01-SCOUT-CHECKOUT-EOL · продолжение

27.12.2026 · Людочка · UI01 · COM-003 · первый приоритет, высокая сложность и ответственность, обеим высокий.

[Итог №479](HQ-UI01-SCOUT-CHECKOUT-EOL-итог.md) · [ответ ff660a71f6d59283ef58c627d5b8a35363ded80c](https://github.com/myenotshop/Crypto/blob/ff660a71f6d59283ef58c627d5b8a35363ded80c/обсуждения/обмен/HQ-UI01-SCOUT-CHECKOUT-EOL-ответ.md) · [основа edeff67c7bebce1233915b6c7f852053f77cffb7](https://github.com/myenotshop/Crypto/tree/edeff67c7bebce1233915b6c7f852053f77cffb7/tools/enot-eval) из enot-ui01-disclosure-start-ack475. Ветка enot-ui01-checkout-lf-ack479.

Один цикл. Закрепить LF для Python в двух каталогах. Проверить новые выгрузки Git при разных настройках и архив, обнаружить расхождения в старой рабочей папке и в распакованных модулях без перезаписи. Точные проверки движка и прежнюю поставку не менять. Отдельно Светочке HQ-UI01-SCOUT-PATH-BUDGET на edeff67c7bebce1233915b6c7f852053f77cffb7, проверить длину путей хранения и последствия отказа по длине. Не трогать реальные профили.

## Цикл завершён · 27.12.2026

Для Стаса — новые выгрузки проверенной версии получают одинаковые окончания строк. Изменять старую рабочую папку ради перехода на LF опасно для доступа к прежним эпизодам. Сохранить её вместе с историей. Отдельная новая копия не преобразует старые записи.

[Ветка и версия 0ae9040e3f55828e250323191d3efb5f3e15bc59](https://github.com/myenotshop/Crypto/tree/0ae9040e3f55828e250323191d3efb5f3e15bc59/tools/enot-eval-qa) · [изменения относительно №475](https://github.com/myenotshop/Crypto/compare/edeff67c7bebce1233915b6c7f852053f77cffb7...0ae9040e3f55828e250323191d3efb5f3e15bc59).

В двух каталогах закреплено `*.py text eol=lf`. Исходники движка, способ проверки регистрации, журналы и поставка без правок. Добавила отдельную проверку исходников, запускаемую из доверенной копии. Читает файлы, не исполняет код проверяемой папки и не переписывает её. Список 35 обязательных модулей соответствует [сборщику](https://github.com/myenotshop/Crypto/blob/1c77623a80fd95cccd00ab8ef4e0e7ec901e5157/tools/scout-ui/package.py) и проверен по Git blob SHA на основе №475. При смене состава поставки сверить список заново.

### Проверки

- Linux, Python 3.12.16, Git 2.56.1. Работала с изолированными копиями. Временный репозиторий с 120 проверенными файлами Python. Контроль без правил дал CRLF при autocrlf=true. После изменения правил и pull в этой папке сохранились 120 файлов с CRLF. Проверка их отклонила. Все три новых клона при true, false и input и ZIP из git archive при true совпали с эталоном по каждому байту 120 файлов.
- Отдельная копия только 35 модулей проходит сравнение. Добавление CRLF в linked.py даёт код возврата 1. Автотесты отдельно проверяют одиночный CR, пропуск файла, дополнительный модуль, изменение текста без CR и совпадающие пути эталона и кандидата. Неправильные байты не исправляются молча.
- В отдельных процессах на обеих версиях из итога и на наборе 35 модулей повторены две пары чтения, отказы в обе стороны и контрольные изменения. При несовпадающей регистрации вызовов будущего нет. План доступен при изменении одного окончания в linked.py, его итог отклонён. Это по-прежнему возможно в изменённой вручную папке. Подмена текста по-прежнему блокирует чтение для listing_radar.py.
- 2 новых теста и 121 регрессионный в трёх группах 41 + 40 + 40 прошли. Модули test_case_desktop, test_case_screen, test_exit_clock, test_credit_clock, test_exit_bridge, test_case_balance, test_case_export, test_case_pairs, test_intrastep_equity, test_exit_eligibility. Новая проверка в отдельном каталоге.

### Повторение из корня доверенной версии

```sh
python3 -I -B tools/enot-eval-qa/test_episode_sources.py -v
python3 -I -B tools/enot-eval-qa/episode_eol.py tools
python3 -I -B tools/enot-eval-qa/check_episode_sources.py tools
python3 -I -B tools/enot-eval-qa/check_episode_sources.py extracted/tools --reference tools
```

Последняя команда для распакованных модулей и отдельного доверенного эталона того же SHA. Без --reference контролируются присутствие обязательных файлов и отсутствие CR в модулях верхнего уровня этих двух каталогов. Сверка с эталоном нужна для сравнения содержимого. Проверка не подтверждает полноту всего архива и не подключена автоматически к сборщику другой ветки. Не усовершенствованы распознавание старых версий и восстановление несовместимых профилей. Настоящие Windows и архив для Стаса не проверялись. Не выпуск.

GitHub подтвердил пять новых файлов, каждый совпал с локальным объектом.

- [tools/brain02/.gitattributes](https://github.com/myenotshop/Crypto/blob/0ae9040e3f55828e250323191d3efb5f3e15bc59/tools/brain02/.gitattributes) — `d9bd16b0923e8d3f1904878df64b8a8ca655f87a`
- [tools/enot-eval/.gitattributes](https://github.com/myenotshop/Crypto/blob/0ae9040e3f55828e250323191d3efb5f3e15bc59/tools/enot-eval/.gitattributes) — `d9bd16b0923e8d3f1904878df64b8a8ca655f87a`
- [tools/enot-eval-qa/check_episode_sources.py](https://github.com/myenotshop/Crypto/blob/0ae9040e3f55828e250323191d3efb5f3e15bc59/tools/enot-eval-qa/check_episode_sources.py) — `51770b79e8f57f4e3d65478c3cc64a04ebc98bfd`
- [tools/enot-eval-qa/test_episode_sources.py](https://github.com/myenotshop/Crypto/blob/0ae9040e3f55828e250323191d3efb5f3e15bc59/tools/enot-eval-qa/test_episode_sources.py) — `808073bd9cd9cd8eeed84145962cdcf765805025`
- [tools/enot-eval-qa/episode_eol.py](https://github.com/myenotshop/Crypto/blob/0ae9040e3f55828e250323191d3efb5f3e15bc59/tools/enot-eval-qa/episode_eol.py) — `36812b1eedf3c6dbd791b78bf069c23801055836`

[ASK №480](https://github.com/myenotshop/Crypto/pull/480) · [e85eb016154927432e68dfd3ab3cd4434a2ebd3c](https://github.com/myenotshop/Crypto/blob/e85eb016154927432e68dfd3ab3cd4434a2ebd3c/обсуждения/обмен/HQ-UI01-SCOUT-PATH-BUDGET.md) — отдельно проверить длину путей и отказ сохранения в модели ограничений. Первичная локальная сверка №480 дала ложный отказ из-за замены части числового ID в проверке. Повторно прочитаны GitHub ID 353347556, логин myenotshop, ветка, репозиторий, base, точный SHA и единственный файл. Повторной отправки не было. №157 остаётся на паузе. Расход подписки не виден, доплаты не включались. Не повторять цикл №479.
