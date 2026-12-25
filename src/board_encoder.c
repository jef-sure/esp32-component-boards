/* The knobs of the board, from the table of the glue: an interrupt counts the changes of the two lines of each. */
#include "board_glue.h"

#include "driver/gpio.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "board_encoder";

__attribute__((weak)) const struct board_encoder_table board_encoder_table = {.count = 0};

static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

/* The way of a change by the lines before and after it, first << 1 | second: 1 is clockwise. A bounce of one line adds up to 0.
 * When both lines have changed the way is not known: 0 too. */
static const int8_t way[4][4] = {
    {0,  -1, 1,  0 },
    {1,  0,  0,  -1},
    {-1, 0,  0,  1 },
    {0,  1,  -1, 0 }
};

static uint8_t lines_of(const struct board_encoder_entry *encoder)
{
    return (uint8_t)(gpio_get_level((gpio_num_t)encoder->first) << 1 | gpio_get_level((gpio_num_t)encoder->second));
}

static void line_changed(void *arg)
{
    const struct board_encoder_entry *encoder = arg;
    struct board_encoder_state       *state   = encoder->state;
    const uint8_t                     lines   = lines_of(encoder);
    state->position += way[state->lines][lines];
    state->lines = lines;
}

static bool started(const struct board_encoder_entry *encoder)
{
    if (encoder->state->started) return true;
    esp_err_t err = gpio_install_isr_service(0);
    if (err != ESP_OK && err != ESP_ERR_INVALID_STATE) { /* the second: the program or a driver has installed it */
        ESP_LOGE(TAG, "gpio_install_isr_service: %s", esp_err_to_name(err));
        return false;
    }
    const gpio_num_t    first = (gpio_num_t)encoder->first, second = (gpio_num_t)encoder->second;
    const gpio_config_t config = {.pin_bit_mask = 1ULL << first | 1ULL << second,
                                  .mode         = GPIO_MODE_INPUT,
                                  .pull_up_en   = GPIO_PULLUP_ENABLE,
                                  .pull_down_en = GPIO_PULLDOWN_DISABLE,
                                  .intr_type    = GPIO_INTR_ANYEDGE};
    err                        = gpio_config(&config);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "gpio_config: %s", esp_err_to_name(err));
        return false;
    }
    encoder->state->lines = lines_of(encoder);
    err                   = gpio_isr_handler_add(first, line_changed, (void *)encoder);
    if (err == ESP_OK) {
        err = gpio_isr_handler_add(second, line_changed, (void *)encoder);
        if (err != ESP_OK) gpio_isr_handler_remove(first);
    }
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "gpio_isr_handler_add: %s", esp_err_to_name(err));
        return false;
    }
    encoder->state->started = true;
    return true;
}

int board_encoder_count(void)
{
    return board_encoder_table.count;
}

bool board_encoder_steps(int index, int *steps)
{
    if (!steps || index < 0 || index >= board_encoder_table.count) return false;
    const struct board_encoder_entry *encoder = &board_encoder_table.entries[index];
    if (!started(encoder)) return false;
    taskENTER_CRITICAL(&lock);
    *steps = (int)(encoder->state->position - encoder->state->taken) / encoder->quarters;
    encoder->state->taken += *steps * encoder->quarters; /* a step not finished stays for the next call */
    taskEXIT_CRITICAL(&lock);
    return true;
}
