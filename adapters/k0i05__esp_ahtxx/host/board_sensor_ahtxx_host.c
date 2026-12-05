/* The AHT10 and AHT20 on the computer, which has no sensors: no handle, and the calls of the library return ESP_ERR_NOT_SUPPORTED. */
#include "boards_esp_ahtxx.h"

ahtxx_handle_t board_aht10(const board_sensor_t *sensor)
{
    (void)sensor;
    return NULL;
}

ahtxx_handle_t board_aht20(const board_sensor_t *sensor)
{
    (void)sensor;
    return NULL;
}

esp_err_t ahtxx_get_status_register(ahtxx_handle_t handle, ahtxx_status_register_t *const reg)
{
    (void)handle;
    (void)reg;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t ahtxx_get_measurement(ahtxx_handle_t handle, float *const temperature, float *const humidity)
{
    (void)handle;
    (void)temperature;
    (void)humidity;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t ahtxx_get_measurements(ahtxx_handle_t handle, float *const temperature, float *const humidity, float *const dewpoint)
{
    (void)handle;
    (void)temperature;
    (void)humidity;
    (void)dewpoint;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t ahtxx_get_busy_status(ahtxx_handle_t handle, bool *const busy)
{
    (void)handle;
    (void)busy;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t ahtxx_get_calibration_status(ahtxx_handle_t handle, bool *const calibrated)
{
    (void)handle;
    (void)calibrated;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t ahtxx_get_status(ahtxx_handle_t handle, bool *const busy, bool *const calibrated)
{
    (void)handle;
    (void)busy;
    (void)calibrated;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t ahtxx_reset(ahtxx_handle_t handle)
{
    (void)handle;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t ahtxx_remove(ahtxx_handle_t handle)
{
    (void)handle;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t ahtxx_delete(ahtxx_handle_t handle)
{
    (void)handle;
    return ESP_ERR_NOT_SUPPORTED;
}

const char *ahtxx_get_fw_version(void)
{
    return "none: the computer has no sensors";
}
