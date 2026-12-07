# Как менять boards

*[In English: CONTRIBUTING.md](CONTRIBUTING.md)*

Для тех, кто меняет сам компонент, а не для программы, которая им пользуется. Вопрос, плата, которой нет в каталоге,
цена или проблема — в issue: его форма спросит, что нужно.

## Как устроен репозиторий

```
catalog/boards/<board>/board.json         плата: единственный источник правды
catalog/devices/, catalog/mcu/            что за чипы на ней, лежат под ней
catalog/modules/<module>/module.json      модуль: части на своей маленькой плате, которые программа подключает к плате
catalog/libraries/                        что каждая библиотека делает с каждым чипом и что требуют её версии
catalog/boards/<board>/sdkconfig.defaults что нужно её чипу, памяти и флешу; строки, которые её выбирают
boards/<board>/<board>.c, board.cmake  клей, сгенерированный из данных и закоммиченный
boards/boards.cmake, Kconfig           тоже сгенерированы, как и зависимости в idf_component.yml
include/boards.h                       что программа спрашивает, по роду
src/                                   ядро: board_info, общие I2C и SPI, задача звука, хук прошивки тача
adapters/<владелец>__<имя>/            код под каждую библиотеку, её публичный заголовок в include/
radio/                                 программы шага прошивки: прошивка радио и программа её обновления
tools/resolve.py, rules.py             плата, как её говорят данные, с тем, что она расширяет, и её чипами; движок правил
tools/boards_gen.py                    данные -> клей, Kconfig, списки, правила манифеста, таблицы README
tools/check_format.py                  схема, правила и их случаи в test/format/
tools/check_boards.py                  сгенерированное совпадает с данными; пины не пересекаются; API полон
tools/board_pins.py                    карта пинов платы и её дерево
tools/board_select.py                  выбор плат проекта: их умолчания, пресеты и lock-файлы
tools/board_radio.py                   шаг прошивки, который держит радио рядом с чипом на esp_hosted программы
tools/board_calibration.py             калибровка тача в данные платы, по логу DGX-DI
tools/board_project.py                 новый проект без редактора или комплект редактора, взятый обратно
tools/boards_mcp.py, project_writer.py редактор рядом с агентом по MCP или один с --serve, и его запись
tools/update_rates.py                  курсы валют каталога, от ЕЦБ
tools/board_bom.py                     что купить для изделия, с ценами диапазонами
tools/take_report.py                   цена из issue на GitHub — в каталог
tools/import_libraries.py              список известных библиотек по чипам, которые они называют, рядом с записями
tools/sync_versions.py                 версии библиотеки в реестре и её теги — в её запись
tools/audit.py                         что нашло чтение библиотеки, рядом с её записью
tools/import_*.py, make_mcu.py         imported/ из других описаний; факты чипа из ESP-IDF
tools/vscode_env.py                    настройки VS Code, нужные проекту плат
imported/                              платы, модули и чипы, взятые из других описаний, с пометкой об этом
editor/                                редактор: что собрать, комплект, проект; и правка каталога. Любой статический сервер из корня, затем /editor/
examples/hello/                        программа начала работы, в том виде, в каком её отдаёт реестр
examples/hello_ui/                     страница dgx-ui на плате, как её отдаёт реестр
examples/hello_board/                  самая маленькая программа, собирается в CI для каждой платы
examples/hello_lvgl/                   LVGL через DGX-LVGL, собирается в CI для каждой платы с графическим дисплеем
examples/local_boards/                 плата и модуль самой программы, в components/local-boards/
examples/multi_board/                  одна программа для двух плат с разными чипами, через пресеты
examples/sound_level/                  насколько громок динамик платы на каждом уровне, на слух на плате
examples/board_report/                 отчёт новой платы для её первой записи в каталоге
test/                                  случаи проверок и заглушки заголовков, чтобы собрать каждый клей на компьютере
docs/en/, docs/ru/                     документация
```

Клей, Kconfig и правила манифеста уже лежат в компоненте: тому, кто берёт его из реестра, ничего генерировать не нужно.
Генератор и проверки нужны только тому, кто меняет данные плат: `tools/check_boards.py` падает в CI, когда то, что лежит
в компоненте, расходится с данными.

## Добавление платы

Скопируйте ближайшую `catalog/boards/<board>/`, отредактируйте `board.json`, напишите её
`sdkconfig.defaults` с причинами в комментариях, запустите
`python3 tools/boards_gen.py --all`, затем `python3 tools/check_boards.py
--host-syntax`. Плата оказывается в меню, в манифесте и в таблице README, и
ни одного из них не нужно трогать. Измерьте тач на плате
(`dgx_di_calibrate_measure` из DGX-DI) и отдайте лог `tools/board_calibration.py`.
См. [docs/ru/adding-a-board.md](docs/ru/adding-a-board.md).

## Перед изменением

```sh
python3 tools/boards_gen.py --all             # клей, Kconfig, списки и таблицы README из данных
python3 tools/check_boards.py --host-syntax  # сгенерированное совпадает с данными, и каждый клей компилируется
python3 tools/check_format.py                # схема, правила, решатель редактора
```

`check_format.py` нужен `jsonschema`, он есть в Python ESP-IDF. Изменение, которое видит человек, идёт в
[CHANGES.md](CHANGES.md), а страница документации меняется в `docs/en/` и `docs/ru/` вместе.
