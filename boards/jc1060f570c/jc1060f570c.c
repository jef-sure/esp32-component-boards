/*
 * The glue of jc1060f570c, made by tools/boards_gen.py from catalog/boards/jc1060f570c/board.json: do not
 * edit by hand: edit the data and generate again (tools/check_boards.py checks the two agree).
 * The data of the board as tables, and the functions of the parts it starts: src/ reads the
 * tables, and what the board has not returns false there, so the contract of boards.h holds
 * at link.
 */
#include "boards.h"
#include "board_glue.h"
/* jef-sure/dgx before 0.12.24: the display's bus is a name from buses: "spi.spi2", "qspi.spi2", "dsi.dsi0", "rgb.rgb0", "p8.i80", "i2c.i2c0" */
#if BOARDS_VERSION_JEF_SURE__DGX < BOARDS_VERSION(0, 12, 24)
#error "jc1060f570c needs jef-sure/dgx 0.12.24 or later"
#endif

#include "sdkconfig.h"

#include "board_display.h"
#include "board_ethernet_emac.h"
#include "board_sound_es8311.h"
#include "board_touch.h"
#include "board_touch_gt911.h"
#include "board_touch_i2c.h"
#include "board_touch_lcd.h"
#include "board_touch_spi.h"
#include "bus/dgx_rgb_esp32.h"
#include "driver/i2s_std.h"
#include "drivers/rgb_panel.h"

/* Guition JC1060F570C: 7-inch 1024x600 JD9165 on 16-bit RGB, GT911 touch, ES8389 sound, Ethernet, RS-485: an ESP32-S31 module. */

/* The buses of the board. */
static const struct board_i2c_pins board_i2c_buses[] = {
    {.port = I2C_NUM_0, .sda = GPIO_NUM_2, .scl = GPIO_NUM_3}, /* i2c.i2c0 */
};
static const struct board_i2s_bus board_i2s_i2s0 = {.port = I2S_NUM_0, .mclk = GPIO_NUM_NC, .bclk = GPIO_NUM_54, .ws = GPIO_NUM_47, .dout = GPIO_NUM_56, .din = GPIO_NUM_16};

/* Every bus of the board, its numbers by name: the kinds the component sets up and the
 * kinds it only keeps for the program, for a program that sets its own hardware up on the
 * board's wiring instead of copying pins. */
static const struct board_bus_field board_bus_fields[] = {{"rgb.rgb0", "data0", 36}, {"rgb.rgb0", "data1", 37}, {"rgb.rgb0", "data2", 38}, {"rgb.rgb0", "data3", 39}, {"rgb.rgb0", "data4", 46}, {"rgb.rgb0", "data5", 7}, {"rgb.rgb0", "data6", 35}, {"rgb.rgb0", "data7", 48}, {"rgb.rgb0", "data8", 49}, {"rgb.rgb0", "data9", 50}, {"rgb.rgb0", "data10", 51}, {"rgb.rgb0", "data11", 4}, {"rgb.rgb0", "data12", 5}, {"rgb.rgb0", "data13", 0}, {"rgb.rgb0", "data14", 1}, {"rgb.rgb0", "data15", 6}, {"rgb.rgb0", "de", 43}, {"rgb.rgb0", "hsync", 44}, {"rgb.rgb0", "hz", 44000000}, {"rgb.rgb0", "pclk", 40}, {"rgb.rgb0", "vsync", 45}, {"i2c.i2c0", "scl", 3}, {"i2c.i2c0", "sda", 2}, {"i2s.i2s0", "bclk", 54}, {"i2s.i2s0", "din", 16}, {"i2s.i2s0", "dout", 56}, {"i2s.i2s0", "ws", 47}, {"rmii.rmii0", "crs_dv", 15}, {"rmii.rmii0", "mdc", 53}, {"rmii.rmii0", "mdio", 10}, {"rmii.rmii0", "ref_clk", 13}, {"rmii.rmii0", "rxd0", 19}, {"rmii.rmii0", "rxd1", 18}, {"rmii.rmii0", "txd0", 8}, {"rmii.rmii0", "txd1", 9}, {"rmii.rmii0", "txen", 12}, {"uart.uart0", "rx", 59}, {"uart.uart0", "tx", 58}, {"uart.uart1", "rx", 11}, {"uart.uart1", "tx", 14}, {"sdmmc.sdmmc0", "clk", 24}, {"sdmmc.sdmmc0", "cmd", 25}, {"sdmmc.sdmmc0", "d0", 20}, {"sdmmc.sdmmc0", "d1", 21}, {"sdmmc.sdmmc0", "d2", 22}, {"sdmmc.sdmmc0", "d3", 23}, {"ethernet", "rst", 17}, {"rs485", "port", 1}, {"rtc", "port", 0}, {"battery", "in", 57}};
const struct board_bus_table board_bus_table = {.fields = board_bus_fields, .count = sizeof(board_bus_fields) / sizeof(board_bus_fields[0])};

const struct board_spi_table board_spi_table = {.count = 0};

/* The board's I2C buses by port: board_glue_i2c makes the master of one at the first ask. */
const struct board_i2c_table board_i2c_table = {.buses = board_i2c_buses, .count = sizeof(board_i2c_buses) / sizeof(board_i2c_buses[0])};

/* lcd: a 1024x600 jd9165 on rgb.rgb0. */
static const dgx_rgb_pins_t display0_pins = {.pclk = GPIO_NUM_40, .hsync = GPIO_NUM_44, .vsync = GPIO_NUM_45, .de = GPIO_NUM_43, .disp = GPIO_NUM_NC, .data = {GPIO_NUM_36, GPIO_NUM_37, GPIO_NUM_38, GPIO_NUM_39, GPIO_NUM_46, GPIO_NUM_7, GPIO_NUM_35, GPIO_NUM_48, GPIO_NUM_49, GPIO_NUM_50, GPIO_NUM_51, GPIO_NUM_4, GPIO_NUM_5, GPIO_NUM_0, GPIO_NUM_1, GPIO_NUM_6}};
static dgx_bus_protocols_t *display0_bus(void)
{
    return dgx_rgb_init(&display0_pins, 44000000);
}

static dgx_screen_t *display0_screen(dgx_bus_protocols_t *bus)
{
#if BOARDS_VERSION_JEF_SURE__DGX >= BOARDS_VERSION(0, 13, 0)
    return dgx_rgb_panel_init(bus, GPIO_NUM_NC, GPIO_NUM_52, 16, DgxScreenRGB, &dgx_rgb_panel_jd9165_1024x600, DgxRgbTwoFrames);
#else
    return dgx_rgb_panel_init(bus, &dgx_rgb_panel_jc1060f570, GPIO_NUM_NC, GPIO_NUM_52, 16, DgxScreenRGB, DgxRgbTwoFrames);
#endif
}

static const struct board_display_panel display_panels[] = {
    {.name = "lcd", .glass_w = 1024, .glass_h = 600, .mm_w = 155, .mm_h = 87, .dir_x = DgxScreenLeftRight, .dir_y = DgxScreenTopBottom, .swap_xy = false, .backlight = GPIO_NUM_NC, .backlight_on = 1, .bus = display0_bus, .screen = display0_screen, .orientation = board_glue_screen_orientation},
};
static struct board_display_started displays_started[1];
const struct board_display_table board_display_table = {.panels = display_panels, .started = displays_started, .count = 1};

/* touch: gt911 on i2c.i2c0, the calibration of its measured board. */
static const dgx_di_aim_t touch0_aims[] = {{.meant_x = 48, .meant_y = 48, .x = 57, .y = 60}, {.meant_x = 975, .meant_y = 48, .x = 965, .y = 75}, {.meant_x = 48, .meant_y = 551, .x = 55, .y = 546}, {.meant_x = 975, .meant_y = 551, .x = 964, .y = 558}, {.meant_x = 512, .meant_y = 48, .x = 513, .y = 60}, {.meant_x = 512, .meant_y = 551, .x = 515, .y = 550}, {.meant_x = 48, .meant_y = 300, .x = 53, .y = 303}, {.meant_x = 975, .meant_y = 300, .x = 964, .y = 309}, {.meant_x = 512, .meant_y = 300, .x = 509, .y = 312}};
static const struct board_touch_calibration touch0_calibrated = {.aims = touch0_aims, .count = 9, .width = 1024, .height = 600, .blink_ms = 0, .gap_ms = 0, .placeholder = false};
static const struct board_touch_panel touch0_panel = {.x_max = 1024, .y_max = 600, .rst = GPIO_NUM_60, .irq = GPIO_NUM_NC, .i2c_port = I2C_NUM_0, .fingers = 5};
static dgx_di_esp_lcd_touch_t touch0_device;
static const uint8_t touch0_addresses[] = {0x5d, 0x14};
static const struct board_touch_gt911 touch0_driver = {.panel = &touch0_panel, .calibrated = &touch0_calibrated, .device = &touch0_device, .addresses = touch0_addresses, .address_count = 2, .i2c_hz = 400000};

static const struct board_touch_entry touch_entries[] = {{.name = "touch", .over = "lcd", .start = board_glue_touch_gt911_start, .gt911 = &touch0_driver}};
static struct board_touch touches_started[1];
static struct board_touch_slot touch_slots[1];
const struct board_touch_slots board_touch_slots = {.slots = touch_slots, .count = 1};
const struct board_touch_table board_touch_table = {.entries = touch_entries, .started = touches_started, .count = 1};

/* sound: es8389 at 48000 Hz. */
static const struct board_sound_es8311 sound0_es8311 = {.chip = BOARD_CODEC_ES8389, .no_mclk = true, .i2s = &board_i2s_i2s0, .i2c_port = I2C_NUM_0, .address = 0x10, .pa = GPIO_NUM_42,
                                                      .pa_voltage = 5.0f, .codec_dac_voltage = 3.3f, .volume = 25};

static const struct board_sound_entry sound_entries[] = {{.name = "sound", .rate = 48000, .init = board_glue_sound_es8311_init, .es8311 = &sound0_es8311}};
static struct board_sound_stream sound_streams[1];
const struct board_sound_table board_sound_table = {.entries = sound_entries, .streams = sound_streams, .count = 1};

static const struct board_button_entry button_entries[] = {{.name = "boot", .pin = 61, .active_low = true}};
const struct board_button_table board_button_table = {.entries = button_entries, .count = 1};

const struct board_radio_table board_radio_table = {.count = 0};

/* ethernet: an ip101 on rmii.rmii0, by esp-idf/espressif/esp_eth on the MAC of the chip. */
static const struct board_ethernet_emac ethernet0_emac = {.phy_address = 1, .rst = GPIO_NUM_17, .mdc = GPIO_NUM_53, .mdio = GPIO_NUM_10, .tx_en = GPIO_NUM_12, .txd0 = GPIO_NUM_8, .txd1 = GPIO_NUM_9, .rxd0 = GPIO_NUM_19, .rxd1 = GPIO_NUM_18, .crs_dv = GPIO_NUM_15, .ref_clk = GPIO_NUM_13, .clock_out = false, .reset_us = 10000, .after_reset_ms = 10};
static const struct board_ethernet_entry ethernet_entries[] = {{.name = "ethernet", .start = board_glue_ethernet_emac_start, .emac = &ethernet0_emac}};
const struct board_ethernet_table board_ethernet_table = {.entries = ethernet_entries, .count = 1};

const struct board_sensor_table board_sensor_table = {.count = 0};

/* What the board is, for board_info(). */
const struct board_data board_data = {.name = "jc1060f570c", .title = "Guition JC1060F570C", .target = "esp32s31"};
