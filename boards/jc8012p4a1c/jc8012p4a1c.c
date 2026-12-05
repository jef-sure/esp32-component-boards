/*
 * The glue of jc8012p4a1c, made by tools/boards_gen.py from catalog/boards/jc8012p4a1c/board.json: do not
 * edit by hand: edit the data and generate again (tools/check_boards.py checks the two agree).
 * The data of the board as tables, and the functions of the parts it starts: src/ reads the
 * tables, and what the board has not returns false there, so the contract of boards.h holds
 * at link.
 */
#include "boards.h"
#include "board_glue.h"

#include "sdkconfig.h"

#include "board_display.h"
#include "board_radio_esp_hosted.h"
#include "board_sound_es8311.h"
#include "board_touch.h"
#include "board_touch_gsl3680.h"
#include "bus/dgx_dsi_esp32.h"
#include "driver/i2s_std.h"
#include "drivers/jd9365.h"

/* Guition JC8012P4A1C: 10.1-inch 800x1280 JD9365 on MIPI-DSI (shown 1280x800), GSL3680 touch (firmware written into it at start), ES8311 sound. */

/* The buses of the board. */
static const struct board_i2c_pins board_i2c_buses[] = {
    {.port = I2C_NUM_0, .sda = GPIO_NUM_7, .scl = GPIO_NUM_8}, /* i2c.i2c0 */
};
static const struct board_i2s_bus board_i2s_i2s0 = {.port = I2S_NUM_0, .mclk = GPIO_NUM_13, .bclk = GPIO_NUM_12, .ws = GPIO_NUM_10, .dout = GPIO_NUM_9, .din = GPIO_NUM_11};

/* Every bus of the board, its numbers by name: the kinds the component sets up and the
 * kinds it only keeps for the program, for a program that sets its own hardware up on the
 * board's wiring instead of copying pins. */
static const struct board_bus_field board_bus_fields[] = {{"dsi.dsi0", "lane_mbps", 1000}, {"dsi.dsi0", "lanes", 2}, {"dsi.dsi0", "phy_ldo_chan", 3}, {"dsi.dsi0", "phy_ldo_mv", 2500}, {"csi.csi0", "lanes", 2}, {"csi.csi0", "phy_ldo_chan", 3}, {"csi.csi0", "phy_ldo_mv", 2500}, {"i2c.i2c0", "scl", 8}, {"i2c.i2c0", "sda", 7}, {"i2s.i2s0", "bclk", 12}, {"i2s.i2s0", "din", 11}, {"i2s.i2s0", "dout", 9}, {"i2s.i2s0", "mclk", 13}, {"i2s.i2s0", "ws", 10}, {"sdio.sdio0", "clk", 18}, {"sdio.sdio0", "cmd", 19}, {"sdio.sdio0", "d0", 14}, {"sdio.sdio0", "d1", 15}, {"sdio.sdio0", "d2", 16}, {"sdio.sdio0", "d3", 17}, {"sdio.sdio0", "reset", 54}, {"uart.uart0", "rx", 38}, {"uart.uart0", "tx", 37}, {"sdmmc.sdmmc0", "clk", 43}, {"sdmmc.sdmmc0", "cmd", 44}, {"sdmmc.sdmmc0", "d0", 39}, {"sdmmc.sdmmc0", "d1", 40}, {"sdmmc.sdmmc0", "d2", 41}, {"sdmmc.sdmmc0", "d3", 42}, {"rtc", "port", 0}, {"led", "data", 26}, {"battery", "in", 52}, {"radio", "io2", 6}, {"clock_32k", "xtal_n", 1}, {"clock_32k", "xtal_p", 0}, {"camera_sensor", "address", 54}, {"camera_sensor", "port", 0}};
const struct board_bus_table board_bus_table = {.fields = board_bus_fields, .count = sizeof(board_bus_fields) / sizeof(board_bus_fields[0])};

const struct board_spi_table board_spi_table = {.count = 0};

/* The board's I2C buses by port: board_glue_i2c makes the master of one at the first ask. */
const struct board_i2c_table board_i2c_table = {.buses = board_i2c_buses, .count = sizeof(board_i2c_buses) / sizeof(board_i2c_buses[0])};

/* lcd: a 800x1280 jd9365 on dsi.dsi0. */
static dgx_bus_protocols_t *display0_bus(void)
{
    return dgx_dsi_init(0, 2, 1000, 3, 2500);
}

static dgx_screen_t *display0_screen(dgx_bus_protocols_t *bus)
{
#if BOARDS_VERSION_JEF_SURE__DGX >= BOARDS_VERSION(0, 11, 0)
    return dgx_jd9365_init(bus, GPIO_NUM_27, GPIO_NUM_23, 16, DgxScreenRGB, DgxDsiTwoFrames);
#else
    return dgx_jd9365_init(bus, GPIO_NUM_27, 16, DgxScreenRGB, DgxDsiTwoFrames);
#endif
}

static const struct board_display_panel display_panels[] = {
#if BOARDS_VERSION_JEF_SURE__DGX >= BOARDS_VERSION(0, 11, 1)
    {.name = "lcd", .glass_w = 800, .glass_h = 1280, .mm_w = 136, .mm_h = 217, .dir_x = DgxScreenRightLeft, .dir_y = DgxScreenTopBottom, .swap_xy = true, .backlight = GPIO_NUM_NC, .backlight_on = 1, .bus = display0_bus, .screen = display0_screen, .orientation = board_glue_screen_orientation},
#elif BOARDS_VERSION_JEF_SURE__DGX >= BOARDS_VERSION(0, 11, 0)
    {.name = "lcd", .glass_w = 800, .glass_h = 1280, .mm_w = 136, .mm_h = 217, .dir_x = DgxScreenRightLeft, .dir_y = DgxScreenTopBottom, .swap_xy = true, .backlight = GPIO_NUM_NC, .backlight_on = 1, .bus = display0_bus, .screen = display0_screen, .orientation = dgx_jd9365_orientation},
#else
    {.name = "lcd", .glass_w = 800, .glass_h = 1280, .mm_w = 136, .mm_h = 217, .dir_x = DgxScreenRightLeft, .dir_y = DgxScreenTopBottom, .swap_xy = true, .backlight = GPIO_NUM_23, .backlight_on = 1, .bus = display0_bus, .screen = display0_screen, .orientation = dgx_jd9365_orientation},
#endif
};
static struct board_display_started displays_started[1];
const struct board_display_table board_display_table = {.panels = display_panels, .started = displays_started, .count = 1};

/* touch: gsl3680 on i2c.i2c0, the calibration of its measured board. */
static const dgx_di_aim_t touch0_aims[] = {{.meant_x = 48, .meant_y = 48, .x = 74, .y = 859}, {.meant_x = 751, .meant_y = 48, .x = 77, .y = 69}, {.meant_x = 48, .meant_y = 1231, .x = 1588, .y = 871}, {.meant_x = 751, .meant_y = 1231, .x = 1591, .y = 81}, {.meant_x = 399, .meant_y = 48, .x = 76, .y = 451}, {.meant_x = 399, .meant_y = 1231, .x = 1590, .y = 463}, {.meant_x = 48, .meant_y = 640, .x = 835, .y = 865}, {.meant_x = 751, .meant_y = 640, .x = 839, .y = 75}, {.meant_x = 399, .meant_y = 640, .x = 837, .y = 457}};
static const struct board_touch_calibration touch0_calibrated = {.aims = touch0_aims, .count = 9, .width = 800, .height = 1280, .blink_ms = 22, .gap_ms = 0, .placeholder = false};
static const struct board_touch_panel touch0_panel = {.x_max = 1664, .y_max = 896, .rst = GPIO_NUM_22, .irq = GPIO_NUM_21, .i2c_port = I2C_NUM_0, .fingers = 5};
static dgx_di_gsl3680_t touch0_device;
static const struct board_touch_gsl3680 touch0_driver = {.panel = &touch0_panel, .calibrated = &touch0_calibrated, .device = &touch0_device};

static const struct board_touch_entry touch_entries[] = {{.name = "touch", .over = "lcd", .start = board_glue_touch_gsl3680_start, .gsl3680 = &touch0_driver}};
static struct board_touch touches_started[1];
static struct board_touch_slot touch_slots[1];
const struct board_touch_slots board_touch_slots = {.slots = touch_slots, .count = 1};
const struct board_touch_table board_touch_table = {.entries = touch_entries, .started = touches_started, .count = 1};

/* sound: es8311 at 22050 Hz. */
static const struct board_sound_es8311 sound0_es8311 = {.i2s = &board_i2s_i2s0, .i2c_port = I2C_NUM_0, .address = 0x18, .pa = GPIO_NUM_20,
                                                      .pa_voltage = 5.0f, .codec_dac_voltage = 3.3f, .volume = 25};

static const struct board_sound_entry sound_entries[] = {{.name = "sound", .rate = 22050, .mixer_volume = 50, .init = board_glue_sound_es8311_init, .es8311 = &sound0_es8311}};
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

const struct board_ethernet_table board_ethernet_table = {.count = 0};

const struct board_sensor_table board_sensor_table = {.count = 0};

/* What the board is, for board_info(). */
const struct board_data board_data = {.name = "jc8012p4a1c", .title = "Guition JC8012P4A1C", .target = "esp32p4"};
