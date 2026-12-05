#pragma once

/*
 * On the computer, in place of include/ahtxx.h of k0i05/esp_ahtxx 1.2.7: its types and the calls of a started sensor, so a
 * program for a board with an AHT10 or AHT20 builds for its window too. The computer has no sensors: no handle is ever
 * given, and every call returns ESP_ERR_NOT_SUPPORTED.
 */
#include <stdbool.h>
#include <stdint.h>

#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum ahtxx_sensor_types_e { AHTXX_AHT10, AHTXX_AHT20, AHTXX_AHT21, AHTXX_AHT25, AHTXX_AHT30 } ahtxx_sensor_types_t;
typedef union __attribute__((packed)) ahtxx_status_register_u {
    struct {
        uint8_t reserved1 : 3;
        bool    calibrated : 1;
        uint8_t reserved2 : 3;
        bool    busy : 1;
    } bits;
    uint8_t reg;
} ahtxx_status_register_t;
typedef struct ahtxx_context_t  ahtxx_context_t;
typedef struct ahtxx_context_t *ahtxx_handle_t;

esp_err_t   ahtxx_get_status_register(ahtxx_handle_t handle, ahtxx_status_register_t *const reg);
esp_err_t   ahtxx_get_measurement(ahtxx_handle_t handle, float *const temperature, float *const humidity);
esp_err_t   ahtxx_get_measurements(ahtxx_handle_t handle, float *const temperature, float *const humidity, float *const dewpoint);
esp_err_t   ahtxx_get_busy_status(ahtxx_handle_t handle, bool *const busy);
esp_err_t   ahtxx_get_calibration_status(ahtxx_handle_t handle, bool *const calibrated);
esp_err_t   ahtxx_get_status(ahtxx_handle_t handle, bool *const busy, bool *const calibrated);
esp_err_t   ahtxx_reset(ahtxx_handle_t handle);
esp_err_t   ahtxx_remove(ahtxx_handle_t handle);
esp_err_t   ahtxx_delete(ahtxx_handle_t handle);
const char *ahtxx_get_fw_version(void);

#ifdef __cplusplus
}
#endif
