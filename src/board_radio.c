/* The radio beside the chip: started by the adapter of its library, from the table of the glue. */
#include "board_glue.h"
#include "esp_log.h"

static const char *TAG = "board_radio";

bool board_radio_start(void)
{
    static bool started;
    if (started) return true;
    if (board_radio_table.off) {
        ESP_LOGW(TAG, "the radio of the board is off: tools/board_select.py --radio on . of jef-sure/boards turns it on");
        return false;
    }
    for (int i = 0; i < board_radio_table.count; ++i) {
        const struct board_radio_entry *entry = &board_radio_table.entries[i];
        if (board_glue_power_for(entry->name) && entry->start(entry)) {
            started = true;
            return true;
        }
    }
    return false;
}
