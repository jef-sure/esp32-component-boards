/* The BME280 on the computer, which has no sensors: no handle, and the calls of the library return ESP_ERR_NOT_SUPPORTED. */
#include "boards_bme280.h"

bme280_handle_t board_bme280(const board_sensor_t *sensor)
{
    (void)sensor;
    return NULL;
}

esp_err_t bme280_delete(bme280_handle_t *sensor)
{
    (void)sensor;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bme280_set_sampling(bme280_handle_t sensor, bme280_sensor_mode mode, bme280_sensor_sampling tempsampling, bme280_sensor_sampling presssampling,
                              bme280_sensor_sampling humsampling, bme280_sensor_filter filter, bme280_standby_duration duration)
{
    (void)sensor;
    (void)mode;
    (void)tempsampling;
    (void)presssampling;
    (void)humsampling;
    (void)filter;
    (void)duration;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bme280_take_forced_measurement(bme280_handle_t sensor)
{
    (void)sensor;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bme280_read_temperature(bme280_handle_t sensor, float *temperature)
{
    (void)sensor;
    (void)temperature;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bme280_read_pressure(bme280_handle_t sensor, float *pressure)
{
    (void)sensor;
    (void)pressure;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bme280_read_humidity(bme280_handle_t sensor, float *humidity)
{
    (void)sensor;
    (void)humidity;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bme280_read_altitude(bme280_handle_t sensor, float seaLevel, float *altitude)
{
    (void)sensor;
    (void)seaLevel;
    (void)altitude;
    return ESP_ERR_NOT_SUPPORTED;
}

esp_err_t bme280_calculates_pressure(bme280_handle_t sensor, float altitude, float atmospheric, float *pressure)
{
    (void)sensor;
    (void)altitude;
    (void)atmospheric;
    (void)pressure;
    return ESP_ERR_NOT_SUPPORTED;
}
