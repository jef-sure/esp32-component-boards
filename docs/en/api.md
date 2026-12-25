# The API: boards.h

`#include "boards.h"`. Every function below exists on every board. The names `board_`,
`boards_`, `BOARD_` and `CONFIG_BOARD_` are the component's: a program or a library on top
names its own otherwise. A function
for a part the board does not have returns `false` (or `NULL`) and leaves its
output untouched; the program needs no `#if` on the board. `boards.h` names no
library: it gives sizes, millimetres and orientation. The handles of a library
come from the header of its adapter, and from there the program uses that library
directly: `boards_dgx.h`, `boards_dgx_di.h`, `boards_dgx_ui.h`, `boards_hd44780.h`. Such a header is for a
board that has the part: a program built for boards without it too includes `boards_dgx.h`
under `#if CONFIG_BOARD_DISPLAY_GRAPHICS` and `boards_dgx_di.h` under `#if CONFIG_BOARD_TOUCH`,
as `examples/hello_board` does, and on a board without the part the header stops the build
and says so. Every public
structure has a typedef ending in `_t`, as `board_display_t`; its tag stays, so a
header of the program can declare it ahead (`struct board_display;`).

A program starts every part of the board — the display, the touch, its own SPI devices — before any other work. On the
ESP32 one DMA serves both SPI hosts, and `spi_bus_initialize` of any host resets it: a transfer on the other host at
that moment breaks, as a picture to a display, a block of an SD card or the data of a device of the program. A display
shows it most: a touch on its own host started after drawing leaves the end of the picture wrong. The glue of an ESP32
board says so beside its table of SPI buses.

## What the board is

```c
typedef struct board_info { const char *name, *title, *target; } board_info_t;
const board_info_t *board_info(void);
```

`name` is the directory in `catalog/boards/` (`"cyd_s028r"`), `title` what the menu
showed, `target` the chip as `CONFIG_IDF_TARGET` names it (`"esp32"`, `"esp32s3"`, `"esp32p4"`, `"esp32c3"`). For the log
and for a settings page, not for deciding what to do: ask by kind instead.

## A graphics display

```c
typedef struct board_display {
    int   width, height; /* as shown, in pixels */
    int   mm_w, mm_h;    /* as shown, in millimetres; 0 when the data has no size */
    int   dir_x, dir_y;  /* BOARD_DIR_FORWARD: left to right, top to bottom; BOARD_DIR_BACKWARD: the other way */
    bool  swap_xy;
    const char *name; /* its name in the data, for the log */
    int   index;      /* its place among the displays of the board */
} board_display_t;
int  board_display_count(void);
bool board_display_init(board_display_t *out);
bool board_display_init_at(int index, board_display_t *out);
bool board_display_orientation(board_display_t *display, int dir_x, int dir_y, bool swap_xy);
```

A board may have several displays. `board_display_init` starts the primary one;
`board_display_init_at` takes its place, 0 is the primary one. A second call gives
the same display. Displays the data joins into one screen (`display_groups`) have
a place of their own: starting it starts both and gives one wider screen. Such a
screen does not turn: `board_display_orientation` returns `false`, and each of the
two keeps its own. `board_touch_start` takes the display the touch covers and
returns `false` for another one.

`board_display_init` brings the panel up with the light on, oriented as the
board shows it (`controls.orientation.start` of the display in the data), and fills `*out`. The
handles of DGX are in `boards_dgx.h`:

```c
dgx_screen_t        *board_dgx_screen(const board_display_t *display);
dgx_bus_protocols_t *board_dgx_bus(const board_display_t *display);
```

The screen is what `dgx_draw.h` draws on. The bus is for what only the bus knows:
on MIPI-DSI, `dgx_dsi_frame_us()` to pace drawing by the panel's frames and
`dgx_dsi_bench()` / `dgx_dsi_tune()` to measure the board once and keep the numbers
(see [calibration.md](calibration.md)). For displays shown as one screen and for the
window of the computer `board_dgx_bus` returns `NULL`.

`board_display_orientation` turns the display: it calls the panel driver's own
orientation function with these values and updates `width`, `height`, `mm_w`,
`mm_h`, `dir_x`, `dir_y`, `swap_xy`. To show the board the other way up, flip
both directions from what init left:

```c
board_display_orientation(&display, -display.dir_x, -display.dir_y, display.swap_xy);
```

The millimetres are the measured size of the picture as shown: DGX-DI's
gestures and the fonts of DGX use them to make a centimetre a centimetre on
every board.

## A character display

```c
typedef struct board_character_display { int cols, rows; } board_character_display_t;
bool board_character_display_init(board_character_display_t *out);
```

An HD44780 the board has, or a module brings: a 2004 on a PCF8574 backpack on
I2C, or a bare one on GPIOs. The display is set up, cleared, its backlight on
where the backpack switches it. `board_hd44780(&lcd)` of `boards_hd44780.h`
gives the `hd44780_t *` for `lcd_set_cursor`, `lcd_write_str` and the rest of
`hd44780.h`. Only when the build has one (`CONFIG_BOARD_DISPLAY_HD44780`) is
hd44780 linked, so include the header under that symbol in a program that runs
on boards without.

## The touch panel

```c
typedef struct board_touch { int fingers; int x_max, y_max; const char *name; int index; } board_touch_t;
int  board_touch_count(void);
bool board_touch_start(const board_display_t *display, board_touch_t *out);
bool board_touch_start_at(int index, const board_display_t *display, board_touch_t *out);
```

Sets a panel up under the display taken before, calibrated by the board's measured
calibration. `board_touch_start` takes the first panel that covers this display,
`board_touch_start_at` a panel by its place. A second call gives the same panel. `out`
may be `NULL`. `boards_dgx_di.h` gives the device and the pointer on it:

```c
dgx_di_device_t  *board_dgx_di_device(const board_touch_t *touch);
dgx_di_pointer_t *board_dgx_di_pointer(const board_touch_t *touch);
```

The pointer follows the display's orientation: after
`board_display_orientation` its coordinates are those of the display in its
orientation now. The task that reads it is the program's:

```c
#include "boards_dgx_di.h"
board_touch_t touch;
board_touch_start(&display, &touch);
dgx_di_pointer_t *pointer = board_dgx_di_pointer(&touch);
for (;;) {
    dgx_di_pointer_read(pointer, now_ms);
    int x, y;
    if (dgx_di_pointer_first(pointer, &x, &y)) { /* the first finger, in pixels of the display */ }
    vTaskDelay(pdMS_TO_TICKS(10));
}
```

The warnings in the log name the call that refused the calibration of the data: the panel range is
not the one of the data, `dgx_di_calibration_make` finds aims that do not span the display, or
`dgx_di_pointer_calibrate` finds it measured on another display size; *a placeholder, not measured*
means the data has `"measured": false`. The touch works in each case, only not straight.

```c
void board_touch_firmware_set(const uint8_t *start, size_t size);
```

The firmware of a panel that keeps none of its own (the GSL3680 of the 10.1-inch
Guition): a program that embeds it gives the bytes here before `board_touch_start`.
Without it the touch of that board is off. See [touch-firmware.md](touch-firmware.md).

## Pages of dgx-ui

```c
#include "boards_dgx_ui.h"
bool board_dgx_ui_run(const dgx_ui_run_t *run);
```

The loop of [dgx-ui](https://github.com/jef-sure/esp32-component-dgx-ui), `dgx_ui_run()` of its `dgx_ui_run.h`, on
the display and the touch of the board: the display started, then the touch before the first picture, and in a copy
of `run` the screen, the touch's pointer and the display's size in mm set. The rest of `run` is the program's: its
page, its appearance, its tickers and handlers. A pointer the program gives is kept. It returns `false` when the display
does not start or the loop runs nothing, else when the program's `message()` ends the loop; the loop runs in the
calling task.

```c
#include "boards_dgx_ui.h"
#include "home.h"  /* made by dgx_ui_tree(): home_add() */
#include "night.h" /* made by dgx_ui_appearance(): night_appearance */

void app_main(void)
{
    board_dgx_ui_run(&(dgx_ui_run_t){.appearance = &night_appearance, .page = home_add});
}
```

The header is the program's alone: the program names `jef-sure/dgx-ui` in its manifest, 0.1.13 or later, which has
`dgx_ui_run.h`, and boards brings no dependency for it. It is for a board with a graphics display. The example
`jef-sure/boards:hello_ui` is a project of one page made this way, a clock; a project of dgx-ui starts from it.

## Sound

```c
typedef struct board_sound { uint32_t rate; int mixer_volume; const char *name; int index; } board_sound_t;
typedef void (*board_sound_source_t)(void *ctx, int16_t *samples, size_t count);
int  board_sound_count(void);
bool board_sound_init(board_sound_t *out);
bool board_sound_init_at(int index, board_sound_t *out);
bool board_sound_start(board_sound_source_t source, void *ctx, uint32_t *rate_out);
bool board_sound_start_at(int index, board_sound_source_t source, void *ctx, uint32_t *rate_out);
void board_sound_source(board_sound_source_t source, void *ctx);
void board_sound_source_at(int index, board_sound_source_t source, void *ctx);
bool board_sound_volume_keep(int percent);
bool board_sound_volume_keep_at(int index, int percent);
```

The functions without `_at` are for the first output. `board_sound_init` sets the
codec, the amplifier or the DAC up and returns its rate and `mixer_volume`, the level
of samples in percent of full scale a program's mixer starts at: the one the person
chose last, which `board_sound_volume_keep` keeps in NVS (1 to 100; false when NVS
cannot be set up), else the level heard comfortable on the speaker of the board in its
data, else 0. How loud is right depends on the room and on who is near, so the data
gives only the first. The component sets NVS up when the program has not, and leaves
a partition NVS cannot take as it is for the program to erase. The header of its
adapter gives the handle of the library: `board_esp_codec_dev()` in
`boards_esp_codec_dev.h` (an ES8311: write with `esp_codec_dev_write`, set the
volume with `esp_codec_dev_set_out_vol`), `board_i2s_channel()` in
`boards_esp_driver_i2s.h` (an amplifier on I2S), `board_dac_continuous()` in
`boards_esp_driver_dac.h` (the DAC of an ESP32, 8 bits a sample). A program with a
mixer of its own writes there itself and does not call `board_sound_start`.

`board_sound_start` does the same setup and runs a task that asks `source` for the
next `count` samples, 16-bit mono at `*rate_out`, and sends them; `ctx` comes back to
`source` with every call, as the mixer of the program it fills from; the writes block
on the hardware, which sets the pace. `source` may be `NULL` for silence and set
later with `board_sound_source`, which returns when the task is out of the previous
source: its context may be freed then, and a source may change itself. The task runs
until the firmware stops, on a stack of `CONFIG_BOARD_SOUND_TASK_STACK` bytes (3072 by
default; *Boards → Stack of the task of the sound*): a source that logs or keeps a buffer
of its own takes more. A second call of either returns the same sound, from any task. A
mixer and a format other than 16-bit mono are for the program: this is the hardware and
its pacing, nothing more.

## Buses

```c
typedef struct board_spi_bus { int host, mosi, miso, sclk; unsigned long hz; } board_spi_bus_t;
const board_spi_bus_t *board_spi_bus(int host);
bool board_spi_taken(int host);
bool board_bus_get(const char *bus, const char *field, long *out);
```

For a program that adds a device of its own. `board_spi_bus(SPI3_HOST)` returns
the pins and the speed of the board's SPI bus on that host; a device goes on it
with its own `cs`.

It returns `NULL` when the board has no such bus, and when the bus has only a
display. DGX sets up such a bus and does not release it between drawings, so a
device of the program would wait for the bus forever.

When the board's data puts a touch panel or an SD card on the display's bus, the
component sets the bus up and the display joins it with `dgx_spi_init_on_bus()`.
The display then holds the bus only while it draws. The program's device can be
used between drawings, but not inside a `dgx_screen_batch_begin()` batch in the
same task: the display holds the bus until the batch ends.

`board_spi_taken` says whether a host is claimed by any bus of the board, SPI or
QSPI, so a free host can be found.

```c
struct i2c_master_bus_t *board_i2c(int port);   /* i2c_master_bus_handle_t of ESP-IDF */
bool board_i2c_taken(int port);
```

`board_i2c(0)` returns the I2C master of the board on port 0. The first call makes it,
from any task, and later calls return the same master, which the parts of the board on
that bus, as a touch panel or a codec, use as well. A
device the program adds goes on it with `i2c_master_bus_add_device`; a second gamepad
of the same address goes on the other port. ESP-IDF takes one master on a port, so a
program makes its own master only on a port `board_i2c_taken` reports free. NULL when
the board names no bus on that port or the master cannot be made.
`board_bus_get("nfc_in_nfc", "cs", &pin)` gives the lines of a device the component does
not set up, by its name in the data, and the bus it is on: `"host"` (an SPI host, as
`SPI3_HOST`, for `board_spi_bus`), `"port"` (of I2C or a UART) and `"address"` (7 bits,
on I2C, when the data gives it). A program so takes a reader with no pin of the board in
its code:

```c
long host, cs;
const board_spi_bus_t *bus;
if (board_bus_get("nfc_in_nfc", "host", &host) && board_bus_get("nfc_in_nfc", "cs", &cs) && (bus = board_spi_bus((int)host)))
    reader = pn532_spi_init(bus->host, bus->sclk, bus->miso, bus->mosi, cs, 0);
```

`board_bus_get("sdio.sdio0", "clk", &pin)` reads any number of any bus
the data names, including the kinds the component does not set up. A list of lines, as the data lines
of a parallel camera, comes by number: `board_bus_get("dvp.dvp0", "data0", &pin)` is the first.

## The buttons

```c
int         board_button_count(void);
const char *board_button_name(int index);
int         board_button_find(const char *name);
bool        board_button(bool *pressed);
bool        board_button_at(int index, bool *pressed);
```

`false` when the board has none; else the pin is set up at the first call and
`*pressed` is its state now. Debouncing and holds are the program's.

A button has the name its data gives it. A button that controls a program has a name of
a gamepad: `up`, `down`, `left`, `right`, `a`, `b`, `start`, `select`, and the program asks
for it by the name: `board_button_find("left")` is its index, -1 on a board with no such
button, where the program takes another way, as the touch. On the computer the buttons are
keys: those of the board shown first, a button named as one of a gamepad on its keys and
another on the key of its first letter (`boot` on B), then the buttons of the gamepad:

| name | keys on the computer |
|---|---|
| `up` | W, the up arrow |
| `left` | A, the left arrow |
| `down` | S, the down arrow |
| `right` | D, the right arrow |
| `a` | Space, J |
| `b` | K, Backspace |
| `start` | Enter |
| `select` | Tab |

## The knobs

```c
int  board_encoder_count(void);
bool board_encoder_steps(int index, int *steps);
```

`false` when the board has no such knob or it could not be set up; else `*steps` is how many
steps the knob was turned since the last call, clockwise plus. A step is a detent. The first
call sets the knob up and gives 0:

```c
int steps;
if (board_encoder_steps(0, &steps)) volume += steps;
```

An interrupt of both lines counts the turns, so a program that is busy drawing loses none, and
the bounces of a contact add up to nothing. The press of a knob is a button of the board, on the
CrowPanel 2.1 `knob`. The window on the computer has no knob.

The first call installs the GPIO interrupt service of ESP-IDF when nothing has. A program that
calls `gpio_install_isr_service()` itself does it before, or takes `ESP_ERR_INVALID_STATE` from it
as installed.

## The radio beside the chip

```c
bool board_radio_start(void);
```

On a board whose Wi-Fi and Bluetooth are in a chip beside it, as the ESP32-C6 of the two
ESP32-P4 boards: waits until that chip answers, before the program calls `esp_wifi_*` or
starts Bluetooth. `false` when the board has no such radio, the program has not turned it on
(`CONFIG_BOARD_RADIO=y`), or it does not answer; a second
call after `true` returns `true`. When the radio runs another esp_hosted than the program,
the log names both versions and the way to bring it to the program's
(`BOARD_RADIO_FORCE=1 idf.py flash`). See [radio.md](radio.md).

## Ethernet

```c
struct esp_netif_obj;
bool board_ethernet_start(struct esp_netif_obj **netif_out); /* netif_out may be NULL */
```

On a board with an Ethernet PHY beside the MAC of the chip, as the IP101 of the ESP32-P4-ETH,
the ESP32-P4-POE-ETH and the JC1060P470C: starts the PHY and the MAC by esp_eth of ESP-IDF and
makes an interface of esp_netif for it, which takes its address by DHCP. The component calls
`esp_netif_init()` and makes the default event loop when the program has not. The program learns
of the link by `ETH_EVENT` and of the address by `IP_EVENT_ETH_GOT_IP`; `*netif_out` is the
`esp_netif_t` of the interface. `false` when the board has no such Ethernet, or it does not start;
a second call after `true` returns `true` and the same interface.

A button on a line of the Ethernet is gone once it starts: on the boards above BOOT is GPIO35,
TXD1 of RMII, and `board_button_at` returns `false` for it after `board_ethernet_start`. A
program that reads the button calls it before.

The PHY runs on the generic PHY driver of esp_eth, with the reset times of the IP101 driver of
ESP-IDF 5.5: ESP-IDF 6 has no IP101 driver of its own.

## Sensors

```c
typedef struct board_sensor {
    const char *name; /* its name in the data, for the log */
    const char *chip; /* its chip in catalog/devices; NULL for a part without one, as a photoresistor */
    int         index; /* its place among the sensors of the board */
} board_sensor_t;
int  board_sensor_count(void);
int  board_sensor_find(const char *role); /* the index of the first with this role, -1 when there is none */
bool board_sensor_start(const char *role, board_sensor_t *out); /* the first with this role that starts */
bool board_sensor_start_at(int index, board_sensor_t *out);
```

The sensors of the board, and of the modules of a board of the program: every part that fills a role of the groups
environment and motion of `catalog/roles.json`, or `power_monitor`. A role is named by its constant of
`boards_roles.h`, which `boards.h` includes: `BOARD_ROLE_HUMIDITY`, `BOARD_ROLE_AIR_CO2`. A role without a variant
takes its variants too: `BOARD_ROLE_AIR` finds a sensor of `air.co2`. A misspelt role does not build.

Starting a sensor does what its library's init does: the component makes the I2C master of its port, finds the
address it answers at among those of the data, and starts it there. The program then reads it through that library,
with the handle the header of the adapter gives. The component reads nothing: each library reads its chip in its own
way, at its own pace. `false` when there is no such sensor, it does not answer, or no adapter starts its chip: then the
log says so, and `board_bus_get` gives its port, address and pins (`board_bus_get("climate_sensor", "port", &port)`).
A second call after `true` returns the same sensor. The computer has no sensors: `board_sensor_count()` is 0. The
headers of the adapters are there all the same, with a stand-in of the calls of each library that returns
`ESP_ERR_NOT_SUPPORTED` and handles that are `NULL`, so one program builds for the board and for its window with no
`#if` and says there that it has no sensor. The stand-in has the calls that read a started sensor, not those that set
it up or reach its registers.

```c
#include "boards_esp_ahtxx.h" /* the AHT10 and AHT20 of k0i05/esp_ahtxx */

board_sensor_t sensor;
if (board_sensor_start(BOARD_ROLE_HUMIDITY, &sensor)) {
    float temperature, humidity;
    if (ahtxx_get_measurement(board_aht10(&sensor), &temperature, &humidity) == ESP_OK) {
        /* ... */
    }
}
```

| Chip | Library | Header | Handle |
|---|---|---|---|
| AHT10, AHT20 | `k0i05/esp_ahtxx` 1.2.7 | `boards_esp_ahtxx.h` | `board_aht10()`, `board_aht20()`: `ahtxx_handle_t` |
| BME280 | `espressif/bme280` 0.1.1, on `espressif/i2c_bus` | `boards_bme280.h` | `board_bme280()`: `bme280_handle_t`; pressure in hPa |
| BMP280 | `k0i05/esp_bmp280` 1.2.7 | `boards_esp_bmp280.h` | `board_bmp280()`: `bmp280_handle_t`; pressure in Pa |
| MPU-6050 | `k0i05/esp_mpu6050` 1.2.7 | `boards_esp_mpu6050.h` | `board_mpu6050()`: `mpu6050_handle_t`; deg/s and g |

A handle function returns `NULL` for a sensor of another chip or one not started. The AHT10 started this way on an
AHT10 module on P3 of the JC3248W535 and measured through `ahtxx_get_measurement`. The BME280 and the BMP280 have the
same registers and tell themselves apart only by their chip ID, 0x60 and 0x58, and each library refuses the other chip:
the log of a refused start says so. Their adapters were built with ESP-IDF 6.1 and 5.5.5; with no such sensor wired, the
start returns `false` and the log says that nothing answers. The MPU-6050 does the same.
Its temperature is that of its own die, so it fills no role of temperature.

## What to include, what to link

The component links the libraries the chosen board needs (DGX, DGX-DI,
hd44780, the touch driver, esp_codec_dev) and their include paths reach the
program through it. A program that runs on boards with and without a part
includes the adapter's header under the symbol that says the part is there:

```c
#if CONFIG_BOARD_DISPLAY_GRAPHICS
#include "boards_dgx.h"
#include "dgx_draw.h"
#endif
#if CONFIG_BOARD_TOUCH
#include "boards_dgx_di.h"
#endif
#if CONFIG_BOARD_DISPLAY_HD44780
#include "boards_hd44780.h"
#endif
#if CONFIG_BOARD_SOUND_ES8311
#include "boards_esp_codec_dev.h"
#endif
#if CONFIG_BOARD_SENSOR_AHTXX
#include "boards_esp_ahtxx.h"
#endif
#if CONFIG_BOARD_SENSOR_BME280
#include "boards_bme280.h"
#endif
#if CONFIG_BOARD_SENSOR_BMP280
#include "boards_esp_bmp280.h"
#endif
#if CONFIG_BOARD_SENSOR_MPU6050
#include "boards_esp_mpu6050.h"
#endif
```

These symbols are numbers, 1 or 0, so that C reads them in `#if`. In a Kconfig of the program an option that needs
the part compares the number: `depends on BOARD_TOUCH != 0`. `depends on BOARD_TOUCH` alone reads a number as no,
and the option is never shown (the probe of the handwritten clock lost its forecast that way).

A program that always has a display may include these headers unconditionally
and name `jef-sure/dgx` in its own manifest as well.
