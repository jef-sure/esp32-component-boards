#pragma once
#include "../dgx_screen.h"
dgx_screen_t *dgx_nv3041a_init(dgx_bus_protocols_t *bus, gpio_num_t rst, gpio_num_t bl, uint8_t bits, dgx_color_order_t cbo);
