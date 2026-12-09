# Adding a board

A board is a directory in `catalog/boards/` with two files. Everything else is
generated.

## Or send a report

Nobody has to write the data to get a board into the catalog. Build `examples/board_report` for your chip with
`idf.py set-target`, flash it, and copy the line that starts with `BOARD_REPORT` into the form
[a board or a module](https://github.com/jef-sure/esp32-component-boards/issues/new?template=board_report.yml),
with what a program cannot know: the display, the PSRAM, a schematic. The program drives no pin unless you set
the pins of an I2C bus in `idf.py menuconfig`: on an unknown board a pin may be anything. A MAC address is not in
the report.

## 1. Describe it

Copy the nearest board:

```sh
cp -r catalog/boards/jc1060p470c catalog/boards/myboard
```

Edit `catalog/boards/myboard/board.json`: `name` must equal the directory name;
then the chip, the buses as the board wires them, the devices on them. The
format is in [data-format.md](data-format.md). Where the data comes from, in order of trust: the
board's schematic, the vendor's examples, a well-kept community pin list, and
measuring the board itself.

When the maker sells versions of a board that differ in hardware, as another
panel or another revision of the chip, each version is a board of its own with
the version in its name, as `myboard_v2`. It takes what it shares with the
other by `extends` ([data-format.md](data-format.md#how-a-board-is-put-together)).
A board named before its maker made a second version keeps its name and says in
`notes` which version it is.

Write `catalog/boards/myboard/sdkconfig.defaults` by hand. Its first two lines
choose the chip and the board; the rest is what the chip, its memory and its
flash need, with the reason for every line in a comment. The reasons matter:
the next person reads them, and the chip's revision or the PSRAM's speed are
easy to get wrong silently.

```
CONFIG_IDF_TARGET="esp32s3"
CONFIG_BOARD_SELECT_MYBOARD=y
CONFIG_ESPTOOLPY_FLASHSIZE_8MB=y
# 8 MB octal PSRAM: the frame buffer lives in it
CONFIG_SPIRAM=y
CONFIG_SPIRAM_MODE_OCT=y
CONFIG_SPIRAM_SPEED_80M=y
```

## 2. Generate and check

```sh
python3 tools/boards_gen.py --all
python3 tools/check_boards.py --host-syntax
python3 tools/board_pins.py myboard
```

The generator writes the glue, `boards/boards.cmake`, `Kconfig`, the
manifest's dependencies and the README tables. The check compares them with
the data, verifies the defaults, the API coverage and the pin map, and
compiles the glue against `test/fake/`. The pin map shows every GPIO and its
owner, with conflicts marked.

A new chip of a library the component already starts is an entry in the record of that
library in `catalog/libraries/`. A new library is a record and, when the component should
start it, a directory in `adapters/` and its `adapter` field; a new kind of part may also need
the generator and the stub headers in
`test/fake/`; a new board of a known kind is data only.

## 3. Build it

```sh
python3 tools/board_select.py myboard examples/hello_board
cd examples/hello_board && idf.py build flash monitor
```

The example prints what it found and draws a frame. `tools/boards_gen.py --all` has put the board into the
matrix of `.github/workflows/build.yml`, between its marks, so CI builds it from now on; `check_boards.py`
fails when the matrix differs from the data.

## 4. Measure the touch

The touch works without a calibration measured on the board, but not
straight. Measure it with DGX-DI's `dgx_di_calibrate_measure` (its example
`touch_check` does it on the board's display), then give the log to
`tools/board_calibration.py`. Until then leave
`"measured": false` in the calibration: the glue warns at start and the README
table says so. See [calibration.md](calibration.md).

## 5. Commit

Commit the data, the defaults and the generated files together: a program
that takes the component from the registry builds without running the
generator. `check_boards.py` in CI refuses a commit where they disagree.

## A board of your own, outside the component

The catalog holds boards and modules anyone can buy. What you connected yourself, and what you
named yourself, stays in your program: `components/local-boards/`, a tree in the layout of `catalog/`.

```
components/local-boards/
    boards/my_board/board.json       kind project over a board of the catalog, or kind board
    modules/my_display/module.json   a module the catalog does not have
    devices/my_chip/device.json      a chip the catalog does not have
```

The tools read this tree before the catalog. A board of the program must not take the name of a
board of the catalog.

```sh
python3 path/to/boards/tools/board_select.py my_board .
idf.py build
```

`board_select.py` makes the glue beside the data and writes `CMakeLists.txt` and `Kconfig.projbuild`
of that directory, and the board joins the menu of the boards: *Board the program runs on* → *A board of this
program*, and under it *Board of this program* chooses it. Each symbol of Kconfig has one definition: a board of the
program raises the hidden symbols of the component through their `…_BY_PROGRAM`, and its file of defaults sets both
lines, `CONFIG_BOARD_SELECT_PROGRAM` and `CONFIG_BOARD_SELECT_<BOARD>`. Without a `sdkconfig.defaults` of its own a board
takes the one of the board it extends. A wire of the board is checked like one of the catalog:
`tools/board_pins.py my_board --project .`. `examples/local_boards` is such a program.
