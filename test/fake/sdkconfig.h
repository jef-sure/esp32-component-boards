#pragma once
/* What the host syntax check pretends the configuration is: a board with a graphics display, a touch and an AHT10, no module. */
#define CONFIG_BOARD_TOUCH 1
#define CONFIG_BOARD_DISPLAY_GRAPHICS 1
#define CONFIG_BOARD_SENSOR_AHTXX 1
#define CONFIG_BOARD_SOUND_TASK_STACK 3072
#define CONFIG_BOARD_DISPLAY_GROUP 1
#define CONFIG_IDF_TARGET "esp32s3"
