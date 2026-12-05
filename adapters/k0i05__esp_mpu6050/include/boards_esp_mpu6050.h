#pragma once

/* The MPU-6050 sensors of boards.h as k0i05/esp_mpu6050 has them. Compiled in when the board has one (CONFIG_BOARD_SENSOR_MPU6050). */
#include "sdkconfig.h"
#if !CONFIG_BOARD_SENSOR_MPU6050 && !CONFIG_IDF_TARGET_LINUX /* the computer has a stand-in of the library: host/ of the adapter */
#error "boards_esp_mpu6050.h: the board chosen has no MPU-6050; a program for such boards too includes it under #if CONFIG_BOARD_SENSOR_MPU6050"
#endif
#include "boards.h"
#include "mpu6050.h"

#ifdef __cplusplus
extern "C" {
#endif

/* The sensor, for mpu6050_get_motion and the rest of mpu6050.h. NULL when it is not an MPU-6050 or not started. */
mpu6050_handle_t board_mpu6050(const board_sensor_t *sensor);

#ifdef __cplusplus
}
#endif
