#pragma once

/* An ES8311 on the board's I2C bus, streaming over an I2S bus, through esp_codec_dev. */
#include "board_glue.h"

/* The codecs the adapter sets up; zero is the ES8311, as glue made before the ES8389 has it. */
enum board_codec_chip { BOARD_CODEC_ES8311 = 0, BOARD_CODEC_ES8389 };

/* A codec on I2C and I2S, an ES8311 or an ES8389. Named after the ES8311, so glue made before the ES8389 still builds. */
struct board_sound_es8311 {
    enum board_codec_chip       chip;
    bool                        no_mclk; /* the codec takes its clock from BCLK; the bus then has no MCLK */
    const struct board_i2s_bus *i2s;
    int                         i2c_port;
    int                         address;  /* 7 bits */
    int                         pa;       /* its amplifier's enable; GPIO_NUM_NC when none */
    float                       pa_voltage, codec_dac_voltage;
    int                         volume;   /* 0..100 */
};

/* The init of a board_sound_entry of the kind es8311. */
bool board_glue_sound_es8311_init(int index, const struct board_sound_entry *entry);
