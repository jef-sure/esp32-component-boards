#pragma once

/* A BME280 of espressif/bme280: the glue gives where it is, the adapter keeps the handle the library made. */
#include "board_glue.h"
#include "boards_bme280.h"

struct board_sensor_bme280 {
    bme280_handle_t handle; /* NULL until started */
};

bool board_glue_sensor_bme280_start(int index, const struct board_sensor_entry *entry);
