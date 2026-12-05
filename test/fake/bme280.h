#pragma once
/* The calls of espressif/bme280 0.1.1 (include/bme280.h) that the adapter makes. */
#include "i2c_bus.h"
typedef void *bme280_handle_t;
bme280_handle_t bme280_create(i2c_bus_handle_t bus, uint8_t dev_addr);
esp_err_t       bme280_delete(bme280_handle_t *sensor);
esp_err_t       bme280_default_init(bme280_handle_t sensor);
