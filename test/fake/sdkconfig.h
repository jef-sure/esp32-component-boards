#pragma once
/* What the host syntax check pretends the configuration is: a board with a graphics display, a touch, an AHT10, a BME280, a BMP280 and an MPU-6050, no module. */
#define CONFIG_BOARD_TOUCH 1
#define CONFIG_BOARD_DISPLAY_GRAPHICS 1
#define CONFIG_BOARD_SENSOR_AHTXX 1
#define CONFIG_BOARD_SENSOR_BME280 1
#define CONFIG_BOARD_SENSOR_BMP280 1
#define CONFIG_BOARD_SENSOR_MPU6050 1
#define CONFIG_BOARD_SOUND_TASK_STACK 3072
#define CONFIG_BOARD_DISPLAY_GROUP 1
#define CONFIG_IDF_TARGET "esp32s3"
