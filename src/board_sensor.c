/* The sensors of the board: each started once, on demand, from the table of the glue. */
#include "board_glue.h"

#include <string.h>

#include "esp_log.h"

static const char *TAG = "board";

int board_sensor_count(void)
{
    return board_sensor_table.count;
}

/* "air" takes "air.co2" too: a role without a variant takes its variants. */
static bool has_role(const struct board_sensor_entry *entry, const char *role)
{
    size_t length = strlen(role);
    for (const char *const *own = entry->roles; *own; ++own)
        if (strncmp(*own, role, length) == 0 && ((*own)[length] == '\0' || (*own)[length] == '.')) return true;
    return false;
}

int board_sensor_find(const char *role)
{
    for (int i = 0; role && i < board_sensor_table.count; ++i)
        if (has_role(&board_sensor_table.entries[i], role)) return i;
    return -1;
}

bool board_sensor_start_at(int index, board_sensor_t *out)
{
    if (index < 0 || index >= board_sensor_table.count) return false;
    const struct board_sensor_entry *entry = &board_sensor_table.entries[index];
    if (!board_sensor_table.started[index]) {
        if (!entry->start) {
            if (entry->chip) ESP_LOGW(TAG, "%s: the component does not start the %s; board_bus_get gives its wiring", entry->name, entry->chip);
            else ESP_LOGW(TAG, "%s: a part without a chip; board_bus_get gives its wiring", entry->name);
            return false;
        }
        if (!board_glue_power_for(entry->name) || !entry->start(index, entry)) return false;
        board_sensor_table.started[index] = true;
    }
    if (out) *out = (board_sensor_t){.name = entry->name, .chip = entry->chip, .index = index};
    return true;
}

bool board_sensor_start(const char *role, board_sensor_t *out)
{
    for (int i = 0; role && i < board_sensor_table.count; ++i)
        if (has_role(&board_sensor_table.entries[i], role) && board_sensor_start_at(i, out)) return true;
    return false;
}
