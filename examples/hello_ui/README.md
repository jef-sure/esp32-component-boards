# hello_ui

*[По-русски: README.ru.md](README.ru.md)*

A program of [dgx-ui](https://github.com/jef-sure/esp32-component-dgx-ui) on a board of jef-sure/boards: one page, a
clock of the time since the start, on the display of the board and with its touch. The page is `main/home.json`, its
appearance `main/night.json`; both are made C when the program is built, and the builder of pages edits them, on the
page "pages" of the editor of boards. `board_dgx_ui_run()` of `boards_dgx_ui.h` runs the loop of dgx-ui on the board.
The components come from the registry.

```sh
idf.py reconfigure
python3 managed_components/jef-sure__boards/tools/board_select.py host --as cyd_s028r .   # or another board of the README
idf.py build && build/host_cyd_s028r/hello_ui.elf
```

The first build is the computer, a window with the display of the board. `idf.py --preset cyd_s028r build flash monitor`
builds and flashes the board itself.

- The made `home.h` declares `clock_tick`, the handler the page names, and the compiler checks `main.c` against it.
- The font is made by DGX at build time of DejaVu Sans of the build machine:
  `sudo apt install libfreetype-dev pkg-config fontconfig fonts-dejavu-core` on Debian and Ubuntu.
- `sdkconfig.defaults` sets a tick of 1 ms, as the loop of dgx-ui waits a tick while a widget asks for time.
