#pragma once

/*
 * On the computer, in place of include/bmp280.h of k0i05/esp_bmp280 1.2.7: its types and the calls of a started sensor that
 * read it, so a program for a board with a BMP280 builds for its window too. The computer has no sensors: no handle is ever
 * given, and every call returns ESP_ERR_NOT_SUPPORTED.
 */
#include <stdbool.h>
#include <stdint.h>

#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum bmp280_power_modes_e {
    BMP280_POWER_MODE_SLEEP   = (0b00),
    BMP280_POWER_MODE_FORCED  = (0b01),
    BMP280_POWER_MODE_FORCED1 = (0b10),
    BMP280_POWER_MODE_NORMAL  = (0b11)
} bmp280_power_modes_t;
typedef struct bmp280_context_t  bmp280_context_t;
typedef struct bmp280_context_t *bmp280_handle_t;

esp_err_t   bmp280_get_measurements(bmp280_handle_t handle, float *const temperature, float *const pressure);
esp_err_t   bmp280_get_temperature(bmp280_handle_t handle, float *const temperature);
esp_err_t   bmp280_get_pressure(bmp280_handle_t handle, float *const pressure);
esp_err_t   bmp280_get_data_status(bmp280_handle_t handle, bool *const ready);
esp_err_t   bmp280_get_power_mode(bmp280_handle_t handle, bmp280_power_modes_t *const power_mode);
esp_err_t   bmp280_set_power_mode(bmp280_handle_t handle, const bmp280_power_modes_t power_mode);
esp_err_t   bmp280_reset(bmp280_handle_t handle);
esp_err_t   bmp280_remove(bmp280_handle_t handle);
esp_err_t   bmp280_delete(bmp280_handle_t handle);
const char *bmp280_get_fw_version(void);

#ifdef __cplusplus
}
#endif
