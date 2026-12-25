/*
 * The port expanders of the board: each is started once, when the first line through it is set or read.
 */
#include <sys/lock.h>

#include "board_glue.h"
#include "esp_log.h"

static const char *TAG = "board_expander";

__attribute__((weak)) const struct board_expander_table board_expander_table = {.count = 0};

/* The driver keeps the levels of all the outputs of a chip, so two tasks do not change them at once. Recursive: the
 * supply of an expander may be switched by a line of another one. */
static _lock_t lock;

static const struct board_expander_calls *started(int index)
{
    const struct board_expander_entry  *entry = &board_expander_table.entries[index];
    const struct board_expander_calls **calls = &board_expander_table.calls[index];
    if (!*calls && board_glue_ready_for(entry->name)) *calls = entry->start(entry);
    return *calls;
}

esp_err_t board_glue_expander_set(const struct board_expander_line *line, int level)
{
    esp_err_t err = ESP_ERR_INVALID_STATE;
    _lock_acquire_recursive(&lock);
    const struct board_expander_calls *calls = started(line->expander);
    if (calls) err = calls->set(&board_expander_table.entries[line->expander], line->bit, level);
    _lock_release_recursive(&lock);
    if (err != ESP_OK)
        ESP_LOGE(TAG, "%s: bit %d set to %d: %s", board_expander_table.entries[line->expander].name, line->bit, level, esp_err_to_name(err));
    return err;
}

esp_err_t board_glue_expander_get(const struct board_expander_line *line, int *level)
{
    esp_err_t err = ESP_ERR_INVALID_STATE;
    _lock_acquire_recursive(&lock);
    const struct board_expander_calls *calls = started(line->expander);
    if (calls) err = calls->get(&board_expander_table.entries[line->expander], line->bit, level);
    _lock_release_recursive(&lock);
    if (err != ESP_OK) ESP_LOGE(TAG, "%s: bit %d read: %s", board_expander_table.entries[line->expander].name, line->bit, esp_err_to_name(err));
    return err;
}
