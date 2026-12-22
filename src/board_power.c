/*
 * The lines of supply the chip switches: each is turned on once, before the first part it feeds starts.
 */
#include <string.h>

#include "board_glue.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "board_power";

__attribute__((weak)) const struct board_power_table board_power_table = {.count = 0};

static bool feeds(const struct board_power_line *line, const char *part)
{
    for (int i = 0; i < line->feeds_count; ++i)
        if (!strcmp(line->feeds[i], part)) return true;
    return false;
}

bool board_glue_power_for(const char *part)
{
    bool ok = true;
    for (int i = 0; i < board_power_table.count; ++i) {
        const struct board_power_line *line = &board_power_table.lines[i];
        if (board_power_table.on[i] || !feeds(line, part)) continue;
        /* the level first, so the line does not pass through the other one when it becomes an output */
        esp_err_t err = gpio_set_level((gpio_num_t)line->gpio, line->level);
        if (err == ESP_OK) err = gpio_set_direction((gpio_num_t)line->gpio, GPIO_MODE_OUTPUT);
        if (err != ESP_OK) {
            ESP_LOGE(TAG, "gpio_set_direction(%d): %s", line->gpio, esp_err_to_name(err));
            ok = false;
            continue;
        }
        board_power_table.on[i] = true;
        if (line->delay_ms) vTaskDelay(pdMS_TO_TICKS(line->delay_ms));
    }
    return ok;
}
