/* The BMP280 on the computer, which has no sensors: no handle, and the calls of the library return ESP_ERR_NOT_SUPPORTED. */
#include "boards_esp_bmp280.h"

bmp280_handle_t board_bmp280(const board_sensor_t *sensor)
{
    (void)sensor;
    return NULL;
}

esp_err_t bmp280_get_measurements(bmp280_handle_t handle, float *const temperature, float *const pressure)
{
    (void)handle;
    (void)temperature;
    (void)pressure;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bmp280_get_temperature(bmp280_handle_t handle, float *const temperature)
{
    (void)handle;
    (void)temperature;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bmp280_get_pressure(bmp280_handle_t handle, float *const pressure)
{
    (void)handle;
    (void)pressure;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bmp280_get_data_status(bmp280_handle_t handle, bool *const ready)
{
    (void)handle;
    (void)ready;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bmp280_get_power_mode(bmp280_handle_t handle, bmp280_power_modes_t *const power_mode)
{
    (void)handle;
    (void)power_mode;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bmp280_set_power_mode(bmp280_handle_t handle, const bmp280_power_modes_t power_mode)
{
    (void)handle;
    (void)power_mode;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bmp280_reset(bmp280_handle_t handle)
{
    (void)handle;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bmp280_remove(bmp280_handle_t handle)
{
    (void)handle;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bmp280_delete(bmp280_handle_t handle)
{
    (void)handle;
    return ESP_ERR_NOT_SUPPORTED;
}

const char *bmp280_get_fw_version(void)
{
    return "none: the computer has no sensors";
}
