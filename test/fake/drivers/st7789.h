#pragma once
#include "../dgx_screen.h"
typedef enum dgx_st7789_resolution_t {
    DGX_ST7789_240X240 = 1,
    DGX_ST7789_240X320 = 2,
    DGX_ST7789_320X240 = 3,
} dgx_st7789_resolution_t;
dgx_screen_t *dgx_st7789_init(dgx_bus_protocols_t *bus, gpio_num_t rst, gpio_num_t backlight, uint8_t bits, dgx_color_order_t cbo, dgx_st7789_resolution_t resolution);
