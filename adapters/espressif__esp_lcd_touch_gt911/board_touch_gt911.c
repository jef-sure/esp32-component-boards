/* A GT911 on the board's I2C bus. */
#include "board_touch_gt911.h"
#include "driver/gpio.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_touch_gt911.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "board";

#define GT911_RESET_MS 10
/* from the end of a reset to the first read, as the driver waits when it chooses the address */
#define GT911_START_MS 60

/* With RST wired and INT not, the driver reads the GT911 10 ms after its reset, before it has started: reset it here */
static bool gt911_reset(gpio_num_t rst)
{
    gpio_set_level(rst, 0);
    esp_err_t err = gpio_set_direction(rst, GPIO_MODE_OUTPUT);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "gpio_set_direction(%d): %s", rst, esp_err_to_name(err));
        return false;
    }
    vTaskDelay(pdMS_TO_TICKS(GT911_RESET_MS));
    gpio_set_level(rst, 1);
    vTaskDelay(pdMS_TO_TICKS(GT911_START_MS));
    return true;
}

esp_lcd_touch_handle_t board_glue_touch_gt911_new(const struct board_touch_gt911 *gt911)
{
    const struct board_touch_panel *touch = gt911->panel;
    i2c_master_bus_handle_t         bus   = board_glue_i2c(touch->i2c_port);
    if (!bus) return NULL;
    esp_lcd_touch_config_t    config = {.x_max = touch->x_max, .y_max = touch->y_max, .rst_gpio_num = (gpio_num_t)touch->rst, .int_gpio_num = (gpio_num_t)touch->irq};
    const bool                choose_address = touch->rst != GPIO_NUM_NC && touch->irq != GPIO_NUM_NC;
    esp_lcd_touch_handle_t    handle         = NULL;
    if (touch->rst != GPIO_NUM_NC && touch->irq == GPIO_NUM_NC) {
        if (!gt911_reset((gpio_num_t)touch->rst)) return NULL;
        config.rst_gpio_num = GPIO_NUM_NC;
    }
    for (int i = 0; i < gt911->address_count && !handle; ++i) {
        esp_lcd_panel_io_handle_t     io;
        esp_lcd_panel_io_i2c_config_t io_config = ESP_LCD_TOUCH_IO_I2C_GT911_CONFIG();
        io_config.dev_addr                      = gt911->addresses[i];
        io_config.scl_speed_hz                  = gt911->i2c_hz;
        /* RST and INT are wired: the driver holds INT at the level of this address during reset, then makes it an
         * input, and ESP-IDF warns once "conflict found for GPIO[n]" for INT: the pin was an output before */
        esp_lcd_touch_io_gt911_config_t address = {.dev_addr = gt911->addresses[i]};
        if (choose_address) config.driver_data = &address;
        if (esp_lcd_new_panel_io_i2c(bus, &io_config, &io) != ESP_OK) continue;
        if (esp_lcd_touch_new_i2c_gt911(io, &config, &handle) != ESP_OK) esp_lcd_panel_io_del(io); /* off the bus: the next address */
    }
    if (!handle) {
        ESP_LOGE(TAG, "esp_lcd_touch_new_i2c_gt911: no touch panel found on the board's I2C bus");
    }
    return handle;
}

bool board_glue_touch_gt911_start(int index, const struct board_touch_entry *entry, const struct board_display *display, struct board_touch *out)
{
    const struct board_touch_gt911 *gt911 = entry->gt911;
    if (!board_dgx_screen(display)) return false;
    esp_lcd_touch_handle_t handle = board_glue_touch_gt911_new(gt911);
    return handle && board_glue_touch_lcd_attach(gt911->device, index, handle, true, gt911->panel, gt911->calibrated, display, out);
}
