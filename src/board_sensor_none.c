/*
 * The table of the sensors when the glue gives none, as the glue of a board of the program made by a component from before
 * it started sensors: weak, so a glue that defines it wins. It lies apart from board_sensor.c, as board_ethernet_none.c does.
 */
#include "board_glue.h"

__attribute__((weak)) const struct board_sensor_table board_sensor_table = {.count = 0};
