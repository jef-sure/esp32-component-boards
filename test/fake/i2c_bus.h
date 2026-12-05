#pragma once
/* The calls of espressif/i2c_bus 1.5.2 (include/i2c_bus.h, on ESP-IDF 5.3 and later) that the adapters make. */
#include "esp_idf_stubs.h"
typedef void *i2c_bus_handle_t;
typedef enum { I2C_MODE_SLAVE, I2C_MODE_MASTER } i2c_mode_t;
typedef struct {
    i2c_mode_t mode;
    int        sda_io_num;
    int        scl_io_num;
    bool       sda_pullup_en;
    bool       scl_pullup_en;
    struct {
        uint32_t clk_speed;
    } master;
    uint32_t clk_flags;
} i2c_config_t;
i2c_bus_handle_t i2c_bus_create(i2c_port_t port, const i2c_config_t *conf);
