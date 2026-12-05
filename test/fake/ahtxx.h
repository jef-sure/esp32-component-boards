#pragma once
/* The calls of k0i05/esp_ahtxx 1.2.7 (include/ahtxx.h) that the adapter makes. */
#include "esp_idf_stubs.h"
typedef enum ahtxx_sensor_types_e { AHTXX_AHT10, AHTXX_AHT20, AHTXX_AHT21, AHTXX_AHT25, AHTXX_AHT30 } ahtxx_sensor_types_t;
typedef struct ahtxx_config_s {
    uint16_t             i2c_address;
    uint32_t             i2c_clock_speed;
    ahtxx_sensor_types_t sensor_type;
} ahtxx_config_t;
typedef struct ahtxx_context_t *ahtxx_handle_t;
esp_err_t ahtxx_init(const i2c_master_bus_handle_t master_handle, const ahtxx_config_t *ahtxx_config, ahtxx_handle_t *const ahtxx_handle);
esp_err_t ahtxx_get_measurement(ahtxx_handle_t handle, float *const temperature, float *const humidity);
