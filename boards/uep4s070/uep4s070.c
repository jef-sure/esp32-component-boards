/*
 * The glue of uep4s070, made by tools/boards_gen.py from catalog/boards/uep4s070/board.json: do not
 * edit by hand: edit the data and generate again (tools/check_boards.py checks the two agree).
 * The data of the board as tables, and the functions of the parts it starts: src/ reads the
 * tables, and what the board has not returns false there, so the contract of boards.h holds
 * at link.
 */
#include "boards.h"
#include "board_glue.h"
/* jef-sure/dgx before 0.12.22: the library of jd9165 starts no panel upside down */
#if BOARDS_VERSION_JEF_SURE__DGX < BOARDS_VERSION(0, 12, 22)
#error "uep4s070 needs jef-sure/dgx 0.12.22 or later"
#endif

#include "sdkconfig.h"

#include "board_display.h"
#include "board_radio_esp_hosted.h"
#include "board_sound_i2s.h"
#include "board_touch.h"
#include "board_touch_gt911.h"
#include "board_touch_i2c.h"
#include "board_touch_lcd.h"
#include "board_touch_spi.h"
#include "bus/dgx_dsi_esp32.h"
#include "driver/i2s_std.h"
#include "drivers/jd9165.h"

/* VIEWE UEP4S070: 7-inch 1024x600 JD9165 on MIPI-DSI, GT911 touch, an NS4168 amplifier and a PDM microphone: an ESP32-P4 with Wi-Fi and BLE in an ESP32-C6-WROOM-1 beside it. */

/* The buses of the board. */
static const struct board_i2c_pins board_i2c_buses[] = {
    {.port = I2C_NUM_0, .sda = GPIO_NUM_7, .scl = GPIO_NUM_8}, /* i2c.i2c0 */
};
static const struct board_i2s_bus board_i2s_i2s0 = {.port = I2S_NUM_0, .mclk = GPIO_NUM_NC, .bclk = GPIO_NUM_33, .ws = GPIO_NUM_32, .dout = GPIO_NUM_34, .din = GPIO_NUM_NC};

/* Every bus of the board, its numbers by name: the kinds the component sets up and the
 * kinds it only keeps for the program, for a program that sets its own hardware up on the
 * board's wiring instead of copying pins. */
static const struct board_bus_field board_bus_fields[] = {{"dsi.dsi0", "lane_mbps", 750}, {"dsi.dsi0", "lanes", 2}, {"dsi.dsi0", "phy_ldo_chan", 3}, {"dsi.dsi0", "phy_ldo_mv", 2500}, {"csi.csi0", "lanes", 2}, {"csi.csi0", "phy_ldo_chan", 3}, {"csi.csi0", "phy_ldo_mv", 2500}, {"i2c.i2c0", "scl", 8}, {"i2c.i2c0", "sda", 7}, {"i2s.i2s0", "bclk", 33}, {"i2s.i2s0", "dout", 34}, {"i2s.i2s0", "ws", 32}, {"sdio.sdio0", "clk", 18}, {"sdio.sdio0", "cmd", 19}, {"sdio.sdio0", "d0", 14}, {"sdio.sdio0", "d1", 15}, {"sdio.sdio0", "d2", 16}, {"sdio.sdio0", "d3", 17}, {"sdio.sdio0", "reset", 54}, {"uart.uart0", "rx", 38}, {"uart.uart0", "tx", 37}, {"uart.uart1", "rx", 11}, {"uart.uart1", "tx", 12}, {"sdmmc.sdmmc0", "clk", 43}, {"sdmmc.sdmmc0", "cmd", 44}, {"sdmmc.sdmmc0", "d0", 39}, {"sdmmc.sdmmc0", "d1", 40}, {"sdmmc.sdmmc0", "d2", 41}, {"sdmmc.sdmmc0", "d3", 42}, {"microphone", "clk", 26}, {"microphone", "data", 27}, {"sd", "power", 45}, {"led", "data", 30}, {"rs485", "port", 1}, {"radio", "io2", 6}, {"usb_serial", "port", 0}, {"clock_32k", "xtal_n", 1}, {"clock_32k", "xtal_p", 0}};
const struct board_bus_table board_bus_table = {.fields = board_bus_fields, .count = sizeof(board_bus_fields) / sizeof(board_bus_fields[0])};

const struct board_spi_table board_spi_table = {.count = 0};

/* The board's I2C buses by port: board_glue_i2c makes the master of one at the first ask. */
const struct board_i2c_table board_i2c_table = {.buses = board_i2c_buses, .count = sizeof(board_i2c_buses) / sizeof(board_i2c_buses[0])};

/* lcd: a 1024x600 jd9165 on dsi.dsi0. */
static dgx_bus_protocols_t *display0_bus(void)
{
    return dgx_dsi_init(0, 2, 750, 3, 2500);
}

static dgx_screen_t *display0_screen(dgx_bus_protocols_t *bus)
{
    return dgx_jd9165_init_with(bus, GPIO_NUM_NC, GPIO_NUM_23, 16, DgxScreenRGB, DgxDsiTwoFrames, &(const dgx_jd9165_options_t){.upside_down = true});
}

static const struct board_display_panel display_panels[] = {
    {.name = "lcd", .glass_w = 1024, .glass_h = 600, .mm_w = 154, .mm_h = 86, .dir_x = DgxScreenLeftRight, .dir_y = DgxScreenTopBottom, .swap_xy = false, .backlight = GPIO_NUM_NC, .backlight_on = 1, .bus = display0_bus, .screen = display0_screen, .orientation = board_glue_screen_orientation},
};
static struct board_display_started displays_started[1];
const struct board_display_table board_display_table = {.panels = display_panels, .started = displays_started, .count = 1};

/* touch: gt911 on i2c.i2c0, the calibration of its measured board. */
static const dgx_di_aim_t touch0_aims[] = {{.meant_x = 48, .meant_y = 48, .x = 972, .y = 548}, {.meant_x = 975, .meant_y = 48, .x = 56, .y = 526}, {.meant_x = 48, .meant_y = 551, .x = 974, .y = 42}, {.meant_x = 975, .meant_y = 551, .x = 49, .y = 24}, {.meant_x = 512, .meant_y = 48, .x = 508, .y = 535}, {.meant_x = 512, .meant_y = 551, .x = 508, .y = 30}, {.meant_x = 48, .meant_y = 300, .x = 981, .y = 286}, {.meant_x = 975, .meant_y = 300, .x = 44, .y = 288}, {.meant_x = 512, .meant_y = 300, .x = 508, .y = 288}};
static const struct board_touch_calibration touch0_calibrated = {.aims = touch0_aims, .count = 9, .width = 1024, .height = 600, .blink_ms = 60, .gap_ms = 0, .placeholder = false};
static const struct board_touch_panel touch0_panel = {.x_max = 1024, .y_max = 600, .rst = GPIO_NUM_20, .irq = GPIO_NUM_21, .i2c_port = I2C_NUM_0, .fingers = 5};
static dgx_di_esp_lcd_touch_t touch0_device;
static const uint8_t touch0_addresses[] = {0x5d, 0x14};
static const struct board_touch_gt911 touch0_driver = {.panel = &touch0_panel, .calibrated = &touch0_calibrated, .device = &touch0_device, .addresses = touch0_addresses, .address_count = 2, .i2c_hz = 400000};

static const struct board_touch_entry touch_entries[] = {{.name = "touch", .over = "lcd", .start = board_glue_touch_gt911_start, .gt911 = &touch0_driver}};
static struct board_touch touches_started[1];
static struct board_touch_slot touch_slots[1];
const struct board_touch_slots board_touch_slots = {.slots = touch_slots, .count = 1};
const struct board_touch_table board_touch_table = {.entries = touch_entries, .started = touches_started, .count = 1};

/* sound: i2s at 22050 Hz. */
static const struct board_sound_i2s_amp sound0_amp = {.pa = GPIO_NUM_31};

static const struct board_sound_entry sound_entries[] = {{.name = "sound", .rate = 22050, .init = board_glue_sound_i2s_init, .i2s = &board_i2s_i2s0, .amp = &sound0_amp}};
static struct board_sound_stream sound_streams[1];
const struct board_sound_table board_sound_table = {.entries = sound_entries, .streams = sound_streams, .count = 1};

static const struct board_button_entry button_entries[] = {{.name = "boot", .pin = 35, .active_low = true}};
const struct board_button_table board_button_table = {.entries = button_entries, .count = 1};

/* radio: an esp32c6 on sdio, by esp-idf/espressif/esp_hosted. The flash step of the component keeps its firmware at the version of the build. */
#if CONFIG_BOARD_RADIO
static const struct board_radio_entry radio_entries[] = {{.name = "radio", .update = true, .start = board_glue_radio_esp_hosted_start}};
const struct board_radio_table board_radio_table = {.entries = radio_entries, .count = 1};
#else
const struct board_radio_table board_radio_table = {.count = 0, .off = true};
#endif

/* The lines of supply the chip switches, in the order of the start: LCM-1.8V, LCM-3.3V. */
static const char *const power_feeds0[] = {"lcd"};
static const char *const power_feeds1[] = {"lcd"};
static const struct board_power_line power_lines[] = {{.gpio = 4, .level = 1, .delay_ms = 30, .feeds = power_feeds0, .feeds_count = 1}, {.gpio = 5, .level = 1, .delay_ms = 0, .feeds = power_feeds1, .feeds_count = 1}};
static bool power_on[2];
const struct board_power_table board_power_table = {.lines = power_lines, .count = 2, .on = power_on};

const struct board_ethernet_table board_ethernet_table = {.count = 0};

const struct board_sensor_table board_sensor_table = {.count = 0};

/* What the board is, for board_info(). */
const struct board_data board_data = {.name = "uep4s070", .title = "VIEWE UEP4S070", .target = "esp32p4"};
