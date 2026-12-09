# For board makers

This page is for companies that make ESP32 boards with displays. It explains
what support in **boards** and **DGX** gives your boards, and what help we need
from you to add or improve that support.

## What this project is

- **[boards](https://jef-sure.github.io/boards/)**
  ([repository](https://github.com/jef-sure/esp32-component-boards))
  is an ESP-IDF component and a catalog of boards described as data. A program
  is written once against a board-agnostic API, and the board is picked at
  build time. The component sets up the display, touch, sound, radio, buttons
  and buses from the board's description.
- **[DGX](https://jef-sure.github.io/dgx/)** (`jef-sure/dgx` in the registry)
  is the graphics
  library underneath: display drivers (SPI, I2C, QSPI, RGB, MIPI-DSI), drawing
  and fonts. **dgx-ui** adds a light widget layer on top of it.
- Every board in the catalog is built in CI with ESP-IDF 5.5 and 6.1. A Linux
  build shows the same program in an SDL2 window, so UI work can start before
  hardware arrives.
- Everything is MIT-licensed and published in the ESP Component Registry
  under `jef-sure`.
- Example: the
  [handwritten clock](https://jef-sure.github.io/handwritten-clock/) runs on
  three different boards from one codebase.
- How this differs from Espressif's esp-bsp and esp_board_manager is
  described in the [boards documentation](https://jef-sure.github.io/boards/).

## What boards is for

- **Write a program once, choose the board at build time.** The program asks
  for parts by kind (a display, a touch panel, a sensor with a given role) and
  never names the board. A part the board lacks is reported as missing, and the
  program goes on without it. The same program runs in a window on the
  computer, at the size of the chosen board's display.
- **A board is data that can be checked.** Pins, buses, devices, connectors and
  the touch calibration measured on the board are kept in `board.json`, with
  the source of each fact: tried on hardware, a schematic, the maker's
  specifications, example code. Scripts check the data, and CI builds every
  board from it.
- **Choosing hardware for a device.** The catalog editor takes what a device
  needs (a display of some size, a reader, a sensor) and offers kits of a board
  and modules that fit: the wires, the voltage levels, the prices, and what is
  not known yet. Then it writes the project. It does for ESP32 boards and
  modules what PCPartPicker does for PC parts.
- **Facts, not popularity.** A library is described by chip: what it does with
  each chip and what its versions need. Stars and dates are shown and decide
  nothing. Where a library of the author competes for a chip, every
  library of that chip is read against the same open rubric. Where a fact is missing, the catalog says so instead of
  guessing.
- **Any board, any library.** The display is one part among others. A board
  may have none. DGX, LVGL (through DGX-LVGL) and other libraries come in
  through adapters on the same terms. Other platforms, Arduino among them, are
  planned.

## What your boards get

- **One program, many boards.** A user who already has code for one board can
  move it to yours by changing the build target, not the code.
- **Visibility.** The catalog editor helps users choose a board and parts
  for their project. A board that is described well is a board that gets
  picked.
- **Working drivers for your panel and touch controller** in an open library,
  outside the LVGL ecosystem, with your board as a tested reference.
- **Fewer support questions.** Users get a configuration that is known to
  work instead of guessing pins and init sequences from forum posts.

## Your boards in the catalog

The [table of boards](https://github.com/jef-sure/esp32-component-boards#the-boards)
lists every board of the catalog with its display, touch and sound, and which
of them were tried on a unit of the board.

The editor also offers boards imported from public descriptions: the board
repositories of Guition, Waveshare, M5Stack and Espressif. Each imported file
keeps its source and the license it came with, and the licenses are in
[imported/licenses](https://github.com/jef-sure/esp32-component-boards/tree/main/imported/licenses).
Nobody has checked the imported data yet. It is marked as such, and a board
moves into the catalog once its description is checked and builds in CI.

## What we need from you

Any one of these helps. You don't need to do all of them.

1. **Sample boards.** The catalog says which parts of each board were tried
   on hardware: display, touch (with calibration measured using DGX-DI),
   backlight and sound where present. Boards we don't have stay untried.
2. **Panel controller documentation.** For controllers such as JD9165,
   JD9365, AXS15231B, NV3041A, ST7701 and similar: the init sequence your
   board uses, timing parameters (for RGB and MIPI-DSI panels), and backlight
   control details. Public datasheets for these chips are often incomplete;
   the values from your own firmware are what we need.
3. **Schematics or pin tables** for boards that have them, especially for
   pins shared between peripherals (SD card, audio, touch interrupt, strapping
   pins).
4. **Redistribution rights for binary blobs.** Some touch controllers need
   firmware loaded by the host program (for example GSL3680). To ship it in
   an MIT-licensed repository we need written permission to redistribute it,
   or a statement of the license it is under.
5. **Corrections.** If a description of your board in the catalog is wrong,
   tell us, or open a pull request.
6. **Prices and shops.** The editor shows what a kit costs. Your official
   shop and price can be given with the
   [price form](https://github.com/jef-sure/esp32-component-boards/issues/new?template=price.yml).

A board description records what its facts stand on, part by part, most
trusted first: tried on hardware, your schematic or the chip's datasheet, your
specifications and pin tables, your example code, community descriptions.
Data from your documents is marked with its level and the document's name. See
[Where the facts come from](data-format.md#where-the-facts-come-from).

## What makes a board easy to support

- **Board revisions that can be told apart.** When a part number changes its
  panel, touch controller or wiring, a user needs a way to know which one they
  have: a version printed on the board, a revision of the schematic, a
  register the chip can read. The JC1060P470C, for example, has shipped in
  three versions: two 7-inch panels that need different init sequences, then a
  newer revision of the ESP32-P4. esptool reports the chip revision. The maker
  tells the panels apart by the factory firmware, which is gone once the board
  is flashed with another program.
- **Connectors named as on the schematic.** Name the connector family
  (MX 1.25, SH 1.0, JST 1.25, 2.54 mm header) and mark pin 1, in the schematic
  and in the specification, and keep the two consistent. Problems we have met
  here: a specification and a schematic that give a different number of
  contacts, or a battery or speaker connector whose order is not clear. The
  editor is going to match modules and cables to a board by connector family,
  so a named connector is what lets it offer parts that plug in.
- **A pin table for each connector,** with the supply and ground pins.
- **The I2C addresses** of every device on the board.
- **Strapping pins** marked, with what is wired to them.
- **A version on every schematic,** and the version a board's batch was built
  to.

## How data from you is used

- Board descriptions go into the public catalog under the MIT license, with
  your company named as the board maker.
- Documents you send privately are used to write the drivers and the board
  description. They are not published unless you say they may be.
- Binary firmware is committed only with your permission, under the terms
  you state, and its license is recorded in `LICENSES.md`.
- Data from you goes through the same checks as any other data, and its level
  is shown. A place in the editor's results cannot be bought: kits are
  ranked by the facts of the boards and parts, not by who made them.

## Adding a board yourself

The shortest way is a report: build `examples/board_report` for the chip, flash
it, and paste the line it prints into the
[board report form](https://github.com/jef-sure/esp32-component-boards/issues/new?template=board_report.yml),
with what a program cannot learn: the display, the PSRAM, a schematic.

To write the description yourself:

1. Copy the nearest `catalog/boards/<board>/` folder and edit `board.json`.
2. Write `sdkconfig.defaults`, with the reason for each setting in a comment.
3. Run `python3 tools/boards_gen.py --all`, then
   `python3 tools/check_boards.py --host-syntax`.
4. Measure touch calibration with DGX-DI and pass the log to
   `tools/board_calibration.py`.
5. Open a pull request.

Details: [Adding a board](adding-a-board.md).

## Contact

Open an issue in
[esp32-component-boards](https://github.com/jef-sure/esp32-component-boards/issues)
or write to anton.petrusevich.mobile@gmail.com.
