/*
 * The glue of crowpanel_rotary_2_1, made by tools/boards_gen.py from catalog/boards/crowpanel_rotary_2_1/board.json: do not
 * edit by hand: edit the data and generate again (tools/check_boards.py checks the two agree).
 * The data of the board as tables, and the functions of the parts it starts: src/ reads the
 * tables, and what the board has not returns false there, so the contract of boards.h holds
 * at link.
 */
#include "boards.h"
#include "board_glue.h"
/* jef-sure/dgx before 0.13.0: the display's bus is a name from buses: "spi.spi2", "qspi.spi2", "dsi.dsi0", "rgb.rgb0", "p8.i80", "i2c.i2c0" */
#if BOARDS_VERSION_JEF_SURE__DGX < BOARDS_VERSION(0, 13, 0)
#error "crowpanel_rotary_2_1 needs jef-sure/dgx 0.13.0 or later"
#endif

#include "sdkconfig.h"

#include "board_display.h"
#include "board_expander_pcf8574.h"
#include "board_touch.h"
#include "board_touch_i2c.h"
#include "board_touch_lcd.h"
#include "board_touch_spi.h"
#include "bus/dgx_rgb_esp32.h"
#include "drivers/rgb_panel.h"
#include "esp_lcd_touch_cst816s.h"

/* Elecrow CrowPanel 2.1 rotary display: A round 2.1-inch 480x480 ST7701S on 16-bit RGB inside a knob that turns and presses, CST826 touch; an ESP32-S3R8 with 16 MB flash and 8 MB octal PSRAM. */

/* The buses of the board. */
static const struct board_i2c_pins board_i2c_buses[] = {
    {.port = I2C_NUM_0, .sda = GPIO_NUM_38, .scl = GPIO_NUM_39}, /* i2c.i2c0 */
};

/* Every bus of the board, its numbers by name: the kinds the component sets up and the
 * kinds it only keeps for the program, for a program that sets its own hardware up on the
 * board's wiring instead of copying pins. */
static const struct board_bus_field board_bus_fields[] = {{"rgb.rgb0", "data0", 5}, {"rgb.rgb0", "data1", 45}, {"rgb.rgb0", "data2", 48}, {"rgb.rgb0", "data3", 47}, {"rgb.rgb0", "data4", 21}, {"rgb.rgb0", "data5", 14}, {"rgb.rgb0", "data6", 13}, {"rgb.rgb0", "data7", 12}, {"rgb.rgb0", "data8", 11}, {"rgb.rgb0", "data9", 10}, {"rgb.rgb0", "data10", 9}, {"rgb.rgb0", "data11", 46}, {"rgb.rgb0", "data12", 3}, {"rgb.rgb0", "data13", 8}, {"rgb.rgb0", "data14", 18}, {"rgb.rgb0", "data15", 17}, {"rgb.rgb0", "de", 40}, {"rgb.rgb0", "hsync", 15}, {"rgb.rgb0", "hz", 16000000}, {"rgb.rgb0", "pclk", 41}, {"rgb.rgb0", "vsync", 7}, {"spi.soft0", "mosi", 1}, {"spi.soft0", "sclk", 2}, {"i2c.i2c0", "hz", 100000}, {"i2c.i2c0", "scl", 39}, {"i2c.i2c0", "sda", 38}, {"uart.uart0", "rx", 44}, {"uart.uart0", "tx", 43}, {"io", "address", 33}, {"io", "port", 0}, {"encoder", "a", 42}, {"encoder", "b", 4}, {"usb", "d_minus", 19}, {"usb", "d_plus", 20}};
const struct board_bus_table board_bus_table = {.fields = board_bus_fields, .count = sizeof(board_bus_fields) / sizeof(board_bus_fields[0])};

const struct board_spi_table board_spi_table = {.count = 0};

/* The board's I2C buses by port: board_glue_i2c makes the master of one at the first ask. */
const struct board_i2c_table board_i2c_table = {.buses = board_i2c_buses, .count = sizeof(board_i2c_buses) / sizeof(board_i2c_buses[0])};

/* lcd: a 480x480 st7701 on rgb.rgb0. */
static const dgx_rgb_pins_t display0_pins = {.pclk = GPIO_NUM_41, .hsync = GPIO_NUM_15, .vsync = GPIO_NUM_7, .de = GPIO_NUM_40, .disp = GPIO_NUM_NC, .data = {GPIO_NUM_5, GPIO_NUM_45, GPIO_NUM_48, GPIO_NUM_47, GPIO_NUM_21, GPIO_NUM_14, GPIO_NUM_13, GPIO_NUM_12, GPIO_NUM_11, GPIO_NUM_10, GPIO_NUM_9, GPIO_NUM_46, GPIO_NUM_3, GPIO_NUM_8, GPIO_NUM_18, GPIO_NUM_17}};
static dgx_bus_protocols_t *display0_bus(void)
{
    return dgx_rgb_init_with(&display0_pins, 16000000, &(const dgx_rgb_options_t){.spi = &(const dgx_rgb_spi_pins_t){.cs = GPIO_NUM_16, .sck = GPIO_NUM_2, .sda = GPIO_NUM_1}});
}

static dgx_screen_t *display0_screen(dgx_bus_protocols_t *bus)
{
    return dgx_rgb_panel_init(bus, GPIO_NUM_NC, GPIO_NUM_6, 16, DgxScreenRGB, &dgx_rgb_panel_st7701_480x480, DgxRgbTwoFrames);
}

static const struct board_display_panel display_panels[] = {
    {.name = "lcd", .glass_w = 480, .glass_h = 480, .mm_w = 53, .mm_h = 53, .dir_x = DgxScreenLeftRight, .dir_y = DgxScreenTopBottom, .swap_xy = false, .backlight = GPIO_NUM_NC, .backlight_on = 1, .bus = display0_bus, .screen = display0_screen, .orientation = board_glue_screen_orientation},
};
static struct board_display_started displays_started[1];
const struct board_display_table board_display_table = {.panels = display_panels, .started = displays_started, .count = 1};

/* touch: espressif/esp_lcd_touch_cst816s on i2c.i2c0, the calibration of its measured board. */
static const dgx_di_aim_t touch0_aims[] = {{.meant_x = 92, .meant_y = 92, .x = 108, .y = 115}, {.meant_x = 387, .meant_y = 92, .x = 375, .y = 115}, {.meant_x = 92, .meant_y = 387, .x = 114, .y = 399}, {.meant_x = 387, .meant_y = 387, .x = 380, .y = 400}, {.meant_x = 240, .meant_y = 30, .x = 256, .y = 34}, {.meant_x = 30, .meant_y = 240, .x = 56, .y = 259}, {.meant_x = 449, .meant_y = 240, .x = 427, .y = 255}, {.meant_x = 240, .meant_y = 240, .x = 244, .y = 258}};
static const struct board_touch_calibration touch0_calibrated = {.aims = touch0_aims, .count = 8, .width = 480, .height = 480, .blink_ms = 100, .gap_ms = 0, .placeholder = false};
static const struct board_touch_panel touch0_panel = {.x_max = 480, .y_max = 480, .rst = GPIO_NUM_NC, .irq = GPIO_NUM_NC, .i2c_port = I2C_NUM_0, .fingers = 1};
static dgx_di_esp_lcd_touch_t touch0_device;
static const struct board_touch_i2c touch0_driver = {.panel = &touch0_panel, .calibrated = &touch0_calibrated, .device = &touch0_device, .io = ESP_LCD_TOUCH_IO_I2C_CST816S_CONFIG(), .address = 0x15, .hz = 100000, .create = esp_lcd_touch_new_i2c_cst816s};

static const struct board_touch_entry touch_entries[] = {{.name = "touch", .over = "lcd", .start = board_glue_touch_i2c_start, .esp_lcd_touch_i2c = &touch0_driver}};
static struct board_touch touches_started[1];
static struct board_touch_slot touch_slots[1];
const struct board_touch_slots board_touch_slots = {.slots = touch_slots, .count = 1};
const struct board_touch_table board_touch_table = {.entries = touch_entries, .started = touches_started, .count = 1};

const struct board_sound_table board_sound_table = {.count = 0};

/* io: a pcf8574 on i2c.i2c0. */
static struct board_expander_pcf8574 expander0_pcf8574;
static const struct board_expander_entry expander_entries[] = {{.name = "io", .i2c_port = 0, .address = 0x21, .hz = 100000, .start = board_glue_expander_pcf8574_start, .pcf8574 = &expander0_pcf8574}};
static const struct board_expander_calls *expander_calls[1];
const struct board_expander_table board_expander_table = {.entries = expander_entries, .calls = expander_calls, .count = 1};

static const struct board_expander_line button0_line = {.expander = 0, .bit = 5};
static const struct board_button_entry button_entries[] = {{.name = "knob", .through = &button0_line, .active_low = true}, {.name = "boot", .pin = 0, .active_low = true}};
const struct board_button_table board_button_table = {.entries = button_entries, .count = 2};

static struct board_encoder_state encoder_states[1];
static const struct board_encoder_entry encoder_entries[] = {{.name = "encoder", .first = 4, .second = 42, .quarters = 2, .state = &encoder_states[0]}};
const struct board_encoder_table board_encoder_table = {.entries = encoder_entries, .count = 1};

const struct board_radio_table board_radio_table = {.count = 0};

/* The lines of supply the chip switches, in the order of the start: VDD_LCD. */
static const char *const power_feeds0[] = {"lcd"};
static const struct board_expander_line power_line0 = {.expander = 0, .bit = 3};
static const struct board_power_line power_lines[] = {{.through = &power_line0, .level = 0, .delay_ms = 20, .feeds = power_feeds0, .feeds_count = 1}};
static bool power_on[1];
const struct board_power_table board_power_table = {.lines = power_lines, .count = 1, .on = power_on};

/* The resets on a port expander, each pulsed before the first of its parts starts. */
static const char *const reset_parts0[] = {"lcd"};
static const char *const reset_parts1[] = {"touch"};
static const struct board_reset_line reset_lines[] = {{.through = {.expander = 0, .bit = 4}, .level = 0, .hold_ms = 10, .after_ms = 120, .parts = reset_parts0, .parts_count = 1}, {.through = {.expander = 0, .bit = 0}, .level = 0, .hold_ms = 10, .after_ms = 120, .parts = reset_parts1, .parts_count = 1}};
static bool resets_done[2];
const struct board_reset_table board_reset_table = {.lines = reset_lines, .count = 2, .done = resets_done};

const struct board_ethernet_table board_ethernet_table = {.count = 0};

const struct board_sensor_table board_sensor_table = {.count = 0};

/* What the board is, for board_info(). */
const struct board_data board_data = {.name = "crowpanel_rotary_2_1", .title = "Elecrow CrowPanel 2.1 rotary display", .target = "esp32s3"};
