#pragma once
/* The calls of k0i05/esp_mpu6050 1.2.7 (include/mpu6050.h) that the adapter makes. */
#include "esp_idf_stubs.h"
typedef struct mpu6050_config_s {
    uint16_t   i2c_address;
    uint32_t   i2c_clock_speed;
    int        low_pass_filter, gyro_clock_source, gyro_full_scale_range, accel_full_scale_range;
    gpio_num_t irq_io_num;
} mpu6050_config_t;
#define I2C_MPU6050_CONFIG_DEFAULT {.i2c_address = 0x68, .i2c_clock_speed = 100000}
typedef struct mpu6050_context_t *mpu6050_handle_t;
esp_err_t mpu6050_init(i2c_master_bus_handle_t master_handle, const mpu6050_config_t *mpu6050_config, mpu6050_handle_t *mpu6050_handle);
