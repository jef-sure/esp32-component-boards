/* The MPU-6050 on the computer, which has no sensors: no handle, and the calls of the library return ESP_ERR_NOT_SUPPORTED. */
#include "boards_esp_mpu6050.h"

mpu6050_handle_t board_mpu6050(const board_sensor_t *sensor)
{
    (void)sensor;
    return NULL;
}

esp_err_t mpu6050_get_status(mpu6050_handle_t handle, bool *fifo_overflow, bool *i2c_master, bool *data_ready)
{
    (void)handle;
    (void)fifo_overflow;
    (void)i2c_master;
    (void)data_ready;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t mpu6050_get_data_status(mpu6050_handle_t handle, bool *ready)
{
    (void)handle;
    (void)ready;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t mpu6050_get_motion(mpu6050_handle_t handle, mpu6050_gyro_data_axes_t *gyro_data, mpu6050_accel_data_axes_t *accel_data, float *temperature)
{
    (void)handle;
    (void)gyro_data;
    (void)accel_data;
    (void)temperature;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t mpu6050_get_rotation(mpu6050_handle_t handle, mpu6050_gyro_data_axes_t *gyro_data)
{
    (void)handle;
    (void)gyro_data;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t mpu6050_get_acceleration(mpu6050_handle_t handle, mpu6050_accel_data_axes_t *accel_data)
{
    (void)handle;
    (void)accel_data;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t mpu6050_get_temperature(mpu6050_handle_t handle, float *temperature)
{
    (void)handle;
    (void)temperature;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t mpu6050_reset(mpu6050_handle_t handle)
{
    (void)handle;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t mpu6050_remove(mpu6050_handle_t handle)
{
    (void)handle;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t mpu6050_delete(mpu6050_handle_t handle)
{
    (void)handle;
    return ESP_ERR_NOT_SUPPORTED;
}

const char *mpu6050_get_fw_version(void)
{
    return "none: the computer has no sensors";
}
