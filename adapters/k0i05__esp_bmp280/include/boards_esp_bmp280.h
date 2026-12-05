#pragma once

/* The BMP280 sensors of boards.h as k0i05/esp_bmp280 has them. Compiled in when the board has one (CONFIG_BOARD_SENSOR_BMP280). */
#include "sdkconfig.h"
#if !CONFIG_BOARD_SENSOR_BMP280 && !CONFIG_IDF_TARGET_LINUX /* the computer has a stand-in of the library: host/ of the adapter */
#error "boards_esp_bmp280.h: the board chosen has no BMP280; a program for such boards too includes it under #if CONFIG_BOARD_SENSOR_BMP280"
#endif
#include "bmp280.h"
#include "boards.h"

#ifdef __cplusplus
extern "C" {
#endif

/* The sensor, for bmp280_get_measurements and the rest of bmp280.h. NULL when it is not a BMP280 or not started. */
bmp280_handle_t board_bmp280(const board_sensor_t *sensor);

#ifdef __cplusplus
}
#endif
