#pragma once

/* A BMP280 of k0i05/esp_bmp280: the glue gives where it is, the adapter keeps the handle the library made. */
#include "board_glue.h"
#include "boards_esp_bmp280.h"

struct board_sensor_bmp280 {
    bmp280_handle_t handle; /* NULL until started */
};

bool board_glue_sensor_bmp280_start(int index, const struct board_sensor_entry *entry);
