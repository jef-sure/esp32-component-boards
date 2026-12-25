#pragma once
#include "../dgx_screen.h"
typedef struct dgx_rgb_pins_t {
    gpio_num_t pclk, hsync, vsync, de, disp;
    gpio_num_t data[16];
} dgx_rgb_pins_t;
dgx_bus_protocols_t *dgx_rgb_init(const dgx_rgb_pins_t *pins, uint32_t pclk_hz);
typedef struct { gpio_num_t cs, sck, sda; } dgx_rgb_spi_pins_t;
typedef struct { const dgx_rgb_spi_pins_t *spi; } dgx_rgb_options_t;
dgx_bus_protocols_t *dgx_rgb_init_with(const dgx_rgb_pins_t *pins, uint32_t pclk_hz, const dgx_rgb_options_t *options);
