#pragma once

/* The BME280 sensors of boards.h as espressif/bme280 has them. Compiled in when the board has one (CONFIG_BOARD_SENSOR_BME280). */
#include "sdkconfig.h"
#if !CONFIG_BOARD_SENSOR_BME280 && !CONFIG_IDF_TARGET_LINUX /* the computer has a stand-in of the library: host/ of the adapter */
#error "boards_bme280.h: the board chosen has no BME280; a program for such boards too includes it under #if CONFIG_BOARD_SENSOR_BME280"
#endif
#include "bme280.h"
#include "boards.h"

#ifdef __cplusplus
extern "C" {
#endif

/* The sensor, for bme280_read_temperature and the rest of bme280.h. NULL when it is not a BME280 or not started. */
bme280_handle_t board_bme280(const board_sensor_t *sensor);

#ifdef __cplusplus
}
#endif
