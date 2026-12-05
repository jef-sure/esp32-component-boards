#pragma once

/* The AHT10 and AHT20 sensors of boards.h as k0i05/esp_ahtxx has them. Compiled in when the board has one (CONFIG_BOARD_SENSOR_AHTXX). */
#include "sdkconfig.h"
#if !CONFIG_BOARD_SENSOR_AHTXX && !CONFIG_IDF_TARGET_LINUX /* the computer has a stand-in of the library: host/ of the adapter */
#error "boards_esp_ahtxx.h: the board chosen has no AHT10 or AHT20; a program for such boards too includes it under #if CONFIG_BOARD_SENSOR_AHTXX"
#endif
#include "ahtxx.h"
#include "boards.h"

#ifdef __cplusplus
extern "C" {
#endif

/* The sensor, for ahtxx_get_measurement and the rest of ahtxx.h. NULL when it is not of that chip or not started. */
ahtxx_handle_t board_aht10(const board_sensor_t *sensor);
ahtxx_handle_t board_aht20(const board_sensor_t *sensor);

#ifdef __cplusplus
}
#endif
