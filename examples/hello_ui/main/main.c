#include "boards_dgx_ui.h"
#include "dgx_ui_text.h"
#include "home.h"  /* made by dgx_ui_tree(): home_add(), and clock_tick declared */
#include "night.h" /* made by dgx_ui_appearance(): night_appearance */

/* The label of the clock, told every second by its "tick_ms": the time since the start, as no clock is set. */
void clock_tick(dgx_ui_t *ui, int i, const dgx_ui_node_t *node, int what, void *ctx)
{
    if (what != DGX_UI_EVENT_TICK) return;
    const uint32_t s = dgx_ui_run_now() / 1000;
    dgx_ui_text_printf(ui, i, "%02u:%02u:%02u", (unsigned)(s / 3600 % 100), (unsigned)(s / 60 % 60), (unsigned)(s % 60));
}

void app_main(void)
{
    /* the page on the display of the board, its touch too: the loop runs in this task */
    board_dgx_ui_run(&(dgx_ui_run_t){.appearance = &night_appearance, .page = home_add});
}
