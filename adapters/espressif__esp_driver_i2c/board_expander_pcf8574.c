/* A PCF8574 on the I2C bus of the board. */
#include "board_expander_pcf8574.h"

#include "esp_log.h"

static const char *TAG = "board_expander";

enum { TIMEOUT_MS = 100, ALL_HIGH = 0xff }; /* ALL_HIGH: the state after power-on, in which every line may be an input */

static esp_err_t latch_write(struct board_expander_pcf8574 *chip, uint8_t latch)
{
    esp_err_t err = i2c_master_transmit(chip->device, &latch, 1, TIMEOUT_MS);
    if (err == ESP_OK) chip->latch = latch;
    return err;
}

static esp_err_t set(const struct board_expander_entry *entry, int bit, int level)
{
    uint8_t mask = (uint8_t)(1u << bit);
    return latch_write(entry->pcf8574, level ? entry->pcf8574->latch | mask : entry->pcf8574->latch & (uint8_t)~mask);
}

static esp_err_t get(const struct board_expander_entry *entry, int bit, int *level)
{
    uint8_t   lines;
    esp_err_t err = i2c_master_receive(entry->pcf8574->device, &lines, 1, TIMEOUT_MS);
    if (err == ESP_OK) *level = lines >> bit & 1;
    return err;
}

const struct board_expander_calls *board_glue_expander_pcf8574_start(const struct board_expander_entry *entry)
{
    static const struct board_expander_calls calls = {.set = set, .get = get};
    struct board_expander_pcf8574           *chip  = entry->pcf8574;
    i2c_master_bus_handle_t                  bus   = board_glue_i2c(entry->i2c_port);
    if (!bus) return NULL;
    const i2c_device_config_t config = {.dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = entry->address, .scl_speed_hz = entry->hz};
    esp_err_t                 err    = i2c_master_bus_add_device(bus, &config, &chip->device);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "i2c_master_bus_add_device: %s: %s", entry->name, esp_err_to_name(err));
        return NULL;
    }
    /* the chip keeps its outputs over a restart of the ESP32 */
    err = latch_write(chip, ALL_HIGH);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "i2c_master_transmit: %s at 0x%02x: %s", entry->name, entry->address, esp_err_to_name(err));
        i2c_master_bus_rm_device(chip->device);
        chip->device = NULL;
        return NULL;
    }
    return &calls;
}
