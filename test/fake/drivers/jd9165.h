#pragma once
#include "../dgx_screen.h"
dgx_screen_t *dgx_jd9165_init(dgx_bus_protocols_t *bus, gpio_num_t rst, gpio_num_t backlight, uint8_t bits, dgx_color_order_t cbo, dgx_dsi_frames_t frames);
typedef struct {
    bool upside_down;
} dgx_jd9165_options_t;
dgx_screen_t *dgx_jd9165_init_with(dgx_bus_protocols_t *bus, gpio_num_t rst, gpio_num_t backlight, uint8_t bits, dgx_color_order_t cbo, dgx_dsi_frames_t frames,
                                   const dgx_jd9165_options_t *options);
