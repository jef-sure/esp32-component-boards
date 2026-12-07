# Changing boards

*[По-русски: CONTRIBUTING.ru.md](CONTRIBUTING.ru.md)*

For those who change the component, not for a program that uses it. A question, a board the catalog lacks, a price
or a problem goes into an issue: its form asks what is needed.

## How the repository is built

```
catalog/boards/<board>/board.json         the board: the only source of truth
catalog/devices/, catalog/mcu/            what its chips are, under it
catalog/modules/<module>/module.json      a module: parts on a small board of their own, wired to a board by a program
catalog/libraries/                        what each library does with each chip, and what its versions require
catalog/boards/<board>/sdkconfig.defaults what its chip, memory and flash need; the lines that choose it
boards/<board>/<board>.c, board.cmake  the glue, generated from the data and committed
boards/boards.cmake, Kconfig           generated too, as are the dependencies of idf_component.yml
include/boards.h                       what a program asks for, by kind
src/                                   the core: board_info, the shared I2C and SPI, the sound task, the firmware hook
adapters/<owner>__<name>/              the code for each library, its public header in include/
radio/                                 the programs of the step of the flash: the firmware of the radio, its update program
tools/resolve.py, rules.py             a board as the data says it, with what it extends and its chips; the engine of the rules
tools/boards_gen.py                    data -> glue, Kconfig, lists, manifest rules, README tables
tools/check_format.py                  the schema, the rules and their cases in test/format/
tools/check_boards.py                  the generated is what the data says; pins do not collide; the API holds
tools/board_pins.py                    the map of a board's pins and its tree
tools/board_select.py                  choose the boards of a project: their defaults, presets and locks
tools/board_radio.py                   the step of the flash that keeps the radio beside the chip at the program's esp_hosted
tools/board_calibration.py             a touch calibration into the data of a board, from the log of DGX-DI
tools/board_project.py                 a new project without the editor, or a kit of the editor taken back
tools/boards_mcp.py, project_writer.py the editor beside an agent over MCP, or alone with --serve, and its writes
tools/board_bom.py                     what to buy for a product, with prices as ranges
tools/take_report.py                   a price from a GitHub issue, into the catalog
tools/update_rates.py                  the exchange rates of the catalog, from the ECB
tools/import_libraries.py              the list of known libraries by the chips they name, beside the records
tools/sync_versions.py                 the versions of a library in the registry and its tags, into its record
tools/audit.py                         what a reading of a library found, kept beside its record
tools/import_*.py, make_mcu.py         imported/ from other descriptions; the facts of a chip from ESP-IDF
tools/vscode_env.py                    the settings of VS Code a project of boards needs
imported/                              boards, modules and chips taken from other descriptions, marked as such
editor/                                the editor: what to build, a kit, a project; and edits of the catalog. Any static server from the root, then /editor/
examples/hello/                        the program of getting started, as the registry hands it out
examples/hello_ui/                     a page of dgx-ui on the board, as the registry hands it out
examples/hello_board/                  the smallest program, built for every board in CI
examples/hello_lvgl/                   LVGL through DGX-LVGL, built in CI for every board with a graphics display
examples/local_boards/                 a board and a module of the program itself, in components/local-boards/
examples/multi_board/                  one program built for two boards of different chips, by presets
examples/sound_level/                  how loud the speaker of a board is at each level, heard on the board
examples/board_report/                 the report of a new board, for its first entry in the catalog
test/                                  the cases of the checks, and fake headers to compile every glue on the host
docs/en/, docs/ru/                     the documentation
```

The glue, the Kconfig and the rules of the manifest are made from the data and lie in the component: whoever takes it
from the registry makes nothing. The generator and the checks are for whoever changes the data of the boards:
`tools/check_boards.py` fails in CI when what lies in the component differs from the data.

## Adding a board

Copy the nearest `catalog/boards/<board>/`, edit `board.json`, write its
`sdkconfig.defaults` with the reasons in comments, run
`python3 tools/boards_gen.py --all`, then `python3 tools/check_boards.py
--host-syntax`. The board is in the menu, the manifest and the README table
without touching any of them. Measure the touch on the board
(`dgx_di_calibrate_measure` of DGX-DI) and give the log to `tools/board_calibration.py`.
See [docs/en/adding-a-board.md](docs/en/adding-a-board.md).

## Before a change

```sh
python3 tools/boards_gen.py --all             # the glue, the Kconfig, the lists and the README tables from the data
python3 tools/check_boards.py --host-syntax  # what is generated is what the data says, and every glue compiles
python3 tools/check_format.py                # the schema, the rules, the solver of the editor
```

`check_format.py` wants `jsonschema`, which the Python of ESP-IDF has. A change that a person sees goes into
[CHANGES.md](CHANGES.md), and a page of the docs changes in `docs/en/` and `docs/ru/` together.
