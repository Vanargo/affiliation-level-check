# Reproduce ALC-01 / Повторение ALC-01

## Windows quick start

Use a fresh checkout, 64-bit Python 3.12.0 and Chrome. Run in PowerShell from the repository root. Installing the environment and fetching the public archives need internet access. Opening the finished HTML does not. No GPU or API key is required.

~~~powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m pip check
& $py -m pytest -q
& $py study.py repeat runs/repeat --download --reference results
Get-Content runs/repeat/status.txt
~~~

If Chrome is missing, install Chromium with `& $py -m playwright install chromium`. If Zenodo is unavailable, obtain the [two fixed inputs](data.md) in `data/` and omit `--download`. The two archives must match their SHA-256 values. A successful repeat ends with `complete` and creates `runs/repeat/affiliation-level-check.html`. Use a new directory for each run. Keep the referenced files intact. A different Python version, processor or math library can change floating-point results. A mismatch stops the comparison and must be investigated.

## Порядок исходного эксперимента

Для повторения опубликованного результата достаточно команд выше. Они устанавливают [зафиксированные версии](../requirements.txt), проверяют малые примеры, скачивают открытые данные и сопоставляют результат с выпуском. Папка запуска должна быть новой. При сбое в ней остаётся статус incomplete. Для работы только с таблицами достаточно [файла HTML](https://github.com/Vanargo/affiliation-level-check/releases/download/v1.0.0/affiliation-level-check.html).

При разработке использованы команды ниже с каталогом уже проверенных архивов. В примере путь заменён на `data`. Ветка final нужна только для исходного эксперимента. Для проверки выпуска используйте repeat.

~~~powershell
& $py study.py prepare runs/interrupted --inputs data
& $py study.py dev runs/locked --inputs data
& $py study.py final runs/final --inputs data --reference runs/locked
~~~

[study.py](../study.py) сохраняет [условия расчёта](../results/freeze.json) до прогноза. Условия отражают исходную версию 514f2b6. Публикация добавляет документацию, примеры и результаты. Подготовка читает все экспертные ответы для отбора и контроля. При прогнозе [models.py](../models.py) получает исходную строку, текст и код, по которому извлекается название. Номер служит для последующего соединения. Только после сохранения прогнозов и их суммы расчёт показателей читает файл итоговых ответов. Разделение процедур программное, исходный архив открыт.

В [predictions.json](../results/predictions.json) каждый массив содержит номер исходной строки, ответы B0, B1, B2, M0, M1, M2, численный результат M1 и признак отсутствия известных фрагментов. В [paired.csv](../results/paired.csv) row и group означают номера строки и группы, truth — ответ экспертов, unanimous — единогласие. Для категорий 1 означает exact, 0 означает ancestor. В [metrics.json](../results/metrics.json) tn и tp — верно определённые вышестоящие и точные, fp и fn — соответствующие ошибки. Пустая доля представлена null.

## Журнал испытаний выпуска

Основания — [план испытаний](verification-plan.md), [проверки на малых примерах](../test_study.py) и [сценарии Chrome](../browser.py). На Windows x64, Python 3.12.0 и Chrome 158.0.8127.37 выполнены шесть автоматизированных тестов и проверки внутри расчёта. В обоих окружениях шесть тестов пройдены. В первом пробном варианте проверка удвоения ошибочно требовала неизменности абсолютных чисел, а очистка оставляла скрытую надпись. Оба исправления проверены до итогового сравнения.

| План | Наблюдение и источник |
|---|---|
| V01–V03 | [Подготовка](../prepare.py) восстановила 1 285 строк, 919 и 366 по частям, точные байты [split.csv](split.csv) и нулевое пересечение ключей. Все 107 824 имени сверены. [Числа и суммы](../results/audit.json). Проверены неизвестные поля, повтор ID, пустые списки, связующая строка, неверный файл и неполный архив |
| V04–V05 | Ручные значения, символы Unicode, повтор слова, граничное сходство, нулевой счёт, неизвестные фрагменты и независимая сумма вкладов совпали с ожидаемыми. Веса и прогнозы совпали при повторе. Ошибка сходимости прерывает обучение, искусственно такой сбой не вызывался |
| V06 | Получены 0,625 и 7/12 для ручного примера. Проверены удвоение, перестановка, пропуск, повтор ключа, отсутствие класса и одинаковые ответы. [Пересчёт](../evaluate.py) сравнивает таблицу с библиотекой и суммой по группам |
| V07 | Для [919 записей разработки](../results/browser-dev.json) и [366 итоговых](../results/browser-final.json) расхождений уровня нет. Наибольшее отличие численных результатов в обоих случаях 2,67 × 10⁻¹⁵ или меньше при допуске 10⁻⁶ |
| V08–V09 | [Chrome](../browser.py) прочитал поля с кавычками и переносом, сохранил отчёты, показал причины ошибок, отклонил повреждения и превышения пределов. После очистки список пуст. В режиме без сети пример работает, при регистрации обращений внешних запросов не было |
| V10 | Остановка после подготовки оставила incomplete. Новый запуск в отдельной папке завершился. [Время и память](../results/resources.json) указаны ниже |
| V11 | В чистой локальной копии с новой установкой библиотек и повторным скачиванием данных совпали все файлы запуска, кроме журналов browser-dev.json и resources.json с замерами. Это внутреннее повторение на той же машине. Сторонней проверки нет |

Встроенный пример открыт, запись Гента найдена, уровень сверён, CSV сохранён и сопоставлен со второй строкой. На отдельной таблице проверено сообщение для неизвестного кода. Все пять действий выполнены автоматизированно. [Пример входа](../examples/sample.csv) и [пример результата](../examples/review.csv) проверены также в русской версии без сети. Справочник содержит обе организации, у второй записи код указывает на университет. Необходимость подсказок человеку не измерялась.

### Измеренные ресурсы

[Основной запуск](../results/resources.json) от подготовки до завершения испытаний занял 16,21 с. Пик памяти процесса Python составил 217,84 МиБ без дочерних процессов браузера. Повтор занял 15,44 с при 217,96 МиБ. Использован центральный процессор с одним потоком вычислительных библиотек. Поле prediction_seconds_and_rss хранит длительность получения ответов в секундах после подготовки признаков и общий объём занятой процессом памяти в байтах сразу после вызова каждого метода. Память отдельных моделей этим способом не измеряется.

[Страница размером 7 466 607 байт](../results/browser-dev.json) обработала 10 пробных строк за 0,0034 с и 10 000 строк размером 5 МиБ за 1,39 с в основном запуске. Для достижения предела использованы повторяющиеся строки с пробелами до длины 4 096 символов в части полей. 10 001 строка и 5 МиБ плюс один байт отклонены по отдельности. Это разовые наблюдения на конкретных примерах. Они не задают предельное время на произвольном тексте.

### Справочные материалы

[Разделение по группам](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html) · [Защита от подбора по итоговым данным](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage) · [Обработка текста](https://scikit-learn.org/1.6/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html) · [Логистическая регрессия](https://scikit-learn.org/1.6/modules/generated/sklearn.linear_model.LogisticRegression.html) · [Случайный лес](https://scikit-learn.org/1.6/modules/generated/sklearn.ensemble.RandomForestClassifier.html).
