#pragma once

/* A PCF8574 on the I2C driver of ESP-IDF: a write of one byte sets its eight lines, a read of one byte gives their levels. */
#include "board_glue.h"

struct board_expander_pcf8574 {
    i2c_master_dev_handle_t device; /* NULL until started */
    uint8_t                 latch;  /* the byte written last */
};

const struct board_expander_calls *board_glue_expander_pcf8574_start(const struct board_expander_entry *entry);
