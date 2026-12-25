/*
 * What a part needs before it starts: the lines of supply the chip switches, each turned on once, before the first part it
 * feeds, and the reset lines on a port expander, each pulsed once, before the first part it resets.
 */
#include <string.h>

#include "board_glue.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "board_power";

__attribute__((weak)) const struct board_power_table board_power_table = {.count = 0};
__attribute__((weak)) const struct board_reset_table board_reset_table = {.count = 0};

static bool named(const char *const *parts, int count, const char *part)
{
    for (int i = 0; i < count; ++i)
        if (!strcmp(parts[i], part)) return true;
    return false;
}

/* Not less than ms: up to a whole tick, and one more, as the current tick is already in part over. */
static void wait_ms(int ms)
{
    if (ms > 0) vTaskDelay((ms + portTICK_PERIOD_MS - 1) / portTICK_PERIOD_MS + 1);
}

static esp_err_t turn_on(const struct board_power_line *line)
{
    if (line->through) return board_glue_expander_set(line->through, line->level);
    /* the level first, so the line does not pass through the other one when it becomes an output */
    esp_err_t err = gpio_set_level((gpio_num_t)line->gpio, line->level);
    if (err == ESP_OK) err = gpio_set_direction((gpio_num_t)line->gpio, GPIO_MODE_OUTPUT);
    if (err != ESP_OK) ESP_LOGE(TAG, "gpio_set_direction(%d): %s", line->gpio, esp_err_to_name(err));
    return err;
}

static bool power_for(const char *part)
{
    bool ok = true;
    for (int i = 0; i < board_power_table.count; ++i) {
        const struct board_power_line *line = &board_power_table.lines[i];
        if (board_power_table.on[i] || !named(line->feeds, line->feeds_count, part)) continue;
        if (turn_on(line) != ESP_OK) {
            ok = false;
            continue;
        }
        board_power_table.on[i] = true;
        wait_ms(line->delay_ms);
    }
    return ok;
}

static bool reset_line(const struct board_reset_line *line)
{
    for (int i = 0; i < line->parts_count; ++i)
        if (!power_for(line->parts[i])) return false;
    if (board_glue_expander_set(&line->through, line->level) != ESP_OK) return false;
    wait_ms(line->hold_ms);
    if (board_glue_expander_set(&line->through, !line->level) != ESP_OK) return false;
    wait_ms(line->after_ms);
    return true;
}

bool board_glue_ready_for(const char *part)
{
    if (!power_for(part)) return false;
    for (int i = 0; i < board_reset_table.count; ++i) {
        const struct board_reset_line *line = &board_reset_table.lines[i];
        if (board_reset_table.done[i] || !named(line->parts, line->parts_count, part)) continue;
        if (!reset_line(line)) return false;
        board_reset_table.done[i] = true;
    }
    return true;
}
