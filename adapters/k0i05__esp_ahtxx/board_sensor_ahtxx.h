#pragma once

/* An AHT10 or an AHT20 of k0i05/esp_ahtxx: the glue gives where it is, the adapter keeps the handle the library made. */
#include "board_glue.h"
#include "boards_esp_ahtxx.h"

struct board_sensor_ahtxx {
    ahtxx_handle_t handle; /* NULL until started */
};

bool board_glue_sensor_aht10_start(int index, const struct board_sensor_entry *entry);
bool board_glue_sensor_aht20_start(int index, const struct board_sensor_entry *entry);
