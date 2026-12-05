#pragma once
/* The calls of k0i05/esp_bmp280 1.2.7 (include/bmp280.h) that the adapter makes. */
#include "esp_idf_stubs.h"
typedef enum { BMP280_IIR_FILTER_OFF } bmp280_iir_filters_t;
typedef enum { BMP280_STANDBY_TIME_250MS = 0b011 } bmp280_standby_times_t;
typedef enum { BMP280_POWER_MODE_NORMAL = 0b11 } bmp280_power_modes_t;
typedef enum { BMP280_PRESSURE_OVERSAMPLING_4X = 0b011 } bmp280_pressure_oversampling_t;
typedef enum { BMP280_TEMPERATURE_OVERSAMPLING_4X = 0b011 } bmp280_temperature_oversampling_t;
typedef struct bmp280_config_s {
    uint16_t                          i2c_address;
    uint32_t                          i2c_clock_speed;
    bmp280_power_modes_t              power_mode;
    bmp280_iir_filters_t              iir_filter;
    bmp280_pressure_oversampling_t    pressure_oversampling;
    bmp280_temperature_oversampling_t temperature_oversampling;
    bmp280_standby_times_t            standby_time;
} bmp280_config_t;
#define I2C_BMP280_CONFIG_DEFAULT                                                                                                            \
    {.i2c_address = 0x77, .i2c_clock_speed = 100000, .power_mode = BMP280_POWER_MODE_NORMAL, .iir_filter = BMP280_IIR_FILTER_OFF,             \
     .pressure_oversampling = BMP280_PRESSURE_OVERSAMPLING_4X, .temperature_oversampling = BMP280_TEMPERATURE_OVERSAMPLING_4X,               \
     .standby_time = BMP280_STANDBY_TIME_250MS}
typedef struct bmp280_context_t *bmp280_handle_t;
esp_err_t bmp280_init(i2c_master_bus_handle_t master_handle, const bmp280_config_t *bmp280_config, bmp280_handle_t *bmp280_handle);
