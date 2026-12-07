# What a new board says about itself

*[По-русски: README.ru.md](README.ru.md)*

A board the catalog does not have gets in by a report: this program prints
what the chip knows of its board, one line of JSON, and the form
[a board or a module](https://github.com/jef-sure/esp32-component-boards/issues/new?template=board_report.yml)
takes it with what a program cannot know: the display, the PSRAM, a
schematic. It needs ESP-IDF only, not the component: the board is not in the
catalog yet, so it is built for its chip.

```sh
idf.py set-target esp32s3          # the chip of the board: esp32, esp32s3, esp32c3, esp32p4, ...
idf.py build flash monitor
```

The line to copy starts with `BOARD_REPORT`. It holds the chip (`target`,
`revision`, `cores`), the version of ESP-IDF (`idf`), the flash (`flash_mb`,
`flash_id`) and `i2c`, the addresses that answered on an I2C bus.

The program drives no pin: on an unknown board a pin may be anything, so
`i2c` stays empty. When you know the pins of an I2C bus, set them in
`idf.py menuconfig`, "Board report", SDA and SCL, and the bus is scanned.
The PSRAM is not started, because that takes the mode it is wired in, which
is what the report has to tell: write it in the form. The MAC address is not
printed, because a report is public.

See [adding a board](../../docs/en/adding-a-board.md) for the other way, a
board described by its data.
