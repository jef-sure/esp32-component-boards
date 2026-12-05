#pragma once

/* An MPU-6050 of k0i05/esp_mpu6050: the glue gives where it is, the adapter keeps the handle the library made. */
#include "board_glue.h"
#include "boards_esp_mpu6050.h"

struct board_sensor_mpu6050 {
    mpu6050_handle_t handle; /* NULL until started */
};

bool board_glue_sensor_mpu6050_start(int index, const struct board_sensor_entry *entry);
