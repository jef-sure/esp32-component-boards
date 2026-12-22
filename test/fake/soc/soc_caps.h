#pragma once
#define SOC_I2C_NUM 2
#define SOC_EMAC_USE_MULTI_IO_MUX 1 /* the ESP32-P4, the one chip with Ethernet in the catalog */
#define SOC_I2S_SUPPORTS_APLL 1 /* the ESP32-S31 and the ESP32-P4 have one; the glue checks the source of the clock with it */
