#pragma once
#include "../dgx_screen.h"
dgx_screen_t *dgx_st7920_init(dgx_bus_protocols_t *bus, gpio_num_t rst, gpio_num_t backlight);
