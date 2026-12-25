#pragma once
#include "../dgx_screen.h"
dgx_bus_protocols_t *dgx_spi_init(spi_host_device_t host, int dma, gpio_num_t mosi, gpio_num_t miso, gpio_num_t sclk, gpio_num_t cs, gpio_num_t dc, int hz);
dgx_bus_protocols_t *dgx_spi_init_on_bus(spi_host_device_t host, gpio_num_t cs, gpio_num_t dc, int hz);
typedef struct { uint8_t spi_mode; bool cs_high; } dgx_spi_options_t;
dgx_bus_protocols_t *dgx_spi_init_with(spi_host_device_t host, int dma, gpio_num_t mosi, gpio_num_t miso, gpio_num_t sclk, gpio_num_t cs, gpio_num_t dc, int hz,
                                       const dgx_spi_options_t *options);
dgx_bus_protocols_t *dgx_spi_init_on_bus_with(spi_host_device_t host, gpio_num_t cs, gpio_num_t dc, int hz, const dgx_spi_options_t *options);
