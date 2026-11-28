#pragma once

/* What the C made of home.json and night.json names of the program: the font and the handler of the clock. */
#include "dgx_fonts.h" /* made by DGX at build time: dgx_font_time */
#include "dgx_ui.h"

void clock_tick(dgx_ui_t *ui, int i, const dgx_ui_node_t *node, int what, void *ctx);
