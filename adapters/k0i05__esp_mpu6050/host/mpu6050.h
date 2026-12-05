#pragma once

/*
 * On the computer, in place of include/mpu6050.h of k0i05/esp_mpu6050 1.2.7: its types and the calls of a started sensor
 * that read it, so a program for a board with an MPU-6050 builds for its window too. The computer has no sensors: no handle
 * is ever given, and every call returns ESP_ERR_NOT_SUPPORTED.
 */
#include <stdbool.h>

#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum mpu6050_gyro_full_scale_ranges_e {
    MPU6050_GYRO_FS_RANGE_250DPS  = (0b00),
    MPU6050_GYRO_FS_RANGE_500DPS  = (0b01),
    MPU6050_GYRO_FS_RANGE_1000DPS = (0b10),
    MPU6050_GYRO_FS_RANGE_2000DPS = (0b11)
} mpu6050_gyro_full_scale_ranges_t;
typedef enum mpu6050_accel_full_scale_ranges_e {
    MPU6050_ACCEL_FS_RANGE_2G  = (0b00),
    MPU6050_ACCEL_FS_RANGE_4G  = (0b01),
    MPU6050_ACCEL_FS_RANGE_8G  = (0b10),
    MPU6050_ACCEL_FS_RANGE_16G = (0b11)
} mpu6050_accel_full_scale_ranges_t;
typedef struct mpu6050_gyro_data_axes_s {
    float x_axis; /* deg/s */
    float y_axis;
    float z_axis;
} mpu6050_gyro_data_axes_t;
typedef struct mpu6050_accel_data_axes_s {
    float x_axis; /* g */
    float y_axis;
    float z_axis;
} mpu6050_accel_data_axes_t;
typedef struct mpu6050_context_t  mpu6050_context_t;
typedef struct mpu6050_context_t *mpu6050_handle_t;

esp_err_t   mpu6050_get_status(mpu6050_handle_t handle, bool *fifo_overflow, bool *i2c_master, bool *data_ready);
esp_err_t   mpu6050_get_data_status(mpu6050_handle_t handle, bool *ready);
esp_err_t   mpu6050_get_motion(mpu6050_handle_t handle, mpu6050_gyro_data_axes_t *gyro_data, mpu6050_accel_data_axes_t *accel_data, float *temperature);
esp_err_t   mpu6050_get_rotation(mpu6050_handle_t handle, mpu6050_gyro_data_axes_t *gyro_data);
esp_err_t   mpu6050_get_acceleration(mpu6050_handle_t handle, mpu6050_accel_data_axes_t *accel_data);
esp_err_t   mpu6050_get_temperature(mpu6050_handle_t handle, float *temperature);
esp_err_t   mpu6050_reset(mpu6050_handle_t handle);
esp_err_t   mpu6050_remove(mpu6050_handle_t handle);
esp_err_t   mpu6050_delete(mpu6050_handle_t handle);
const char *mpu6050_get_fw_version(void);

#ifdef __cplusplus
}
#endif
