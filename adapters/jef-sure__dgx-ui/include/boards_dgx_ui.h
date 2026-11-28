#pragma once

/* The page of a program of dgx-ui run on the display and the touch of the board. Header only: the program takes dgx-ui
 * itself, and boards brings no dependency for it. */
#include "sdkconfig.h"
#if !CONFIG_BOARD_DISPLAY_GRAPHICS
#error "boards_dgx_ui.h: the board chosen has no graphics display"
#endif
#if !__has_include("dgx_ui_run.h")
#error "boards_dgx_ui.h: dgx_ui_run.h is in jef-sure/dgx-ui 0.1.13 and later"
#endif
#include "boards.h"
#include "boards_dgx.h"
#if CONFIG_BOARD_TOUCH
#include "boards_dgx_di.h"
#endif
#include "dgx_ui_run.h"
#include "esp_log.h"

#ifdef __cplusplus
extern "C" {
#endif

/* dgx_ui_run() of the program's run on the board: the display started, then the touch before the first picture, and
 * the screen, the touch and the display's size in mm set in a copy of run; a pointer the program gives is kept.
 * Returns false when the display does not start or dgx_ui_run() runs nothing, else when the program's message() ends
 * the loop. */
static inline bool board_dgx_ui_run(const dgx_ui_run_t *run)
{
    static const char *TAG     = "boards_dgx_ui";
    board_display_t    display = {0};
    if (!board_display_init(&display)) {
        ESP_LOGE(TAG, "board_display_init: the display did not start");
        return false;
    }
    dgx_ui_run_t on = *run;
    on.scr          = board_dgx_screen(&display);
    on.mm_w         = display.mm_w;
    on.mm_h         = display.mm_h;
#if CONFIG_BOARD_TOUCH
    board_touch_t touch;
    if (!on.pointer && board_touch_start(&display, &touch)) on.pointer = board_dgx_di_pointer(&touch);
#endif
    return dgx_ui_run(&on);
}

#ifdef __cplusplus
}
#endif
