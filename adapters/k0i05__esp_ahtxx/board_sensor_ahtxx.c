/*
 * An AHT10 or an AHT20 of k0i05/esp_ahtxx on the I2C master of the board. The addresses of the data are probed first and
 * ahtxx_init runs once, at the one that answers: at an address with no device it logs an error and waits 120 ms first.
 */
#include "board_sensor_ahtxx.h"

#include "esp_log.h"

static const char *TAG = "board";

enum { PROBE_MS = 50 };

static bool ahtxx_start(const struct board_sensor_entry *entry, ahtxx_sensor_types_t type)
{
    const struct board_sensor_i2c *i2c = entry->i2c;
    i2c_master_bus_handle_t        bus = board_glue_i2c(i2c->port);
    if (!bus) {
        ESP_LOGE(TAG, "board_glue_i2c: no I2C bus on port %d for %s", i2c->port, entry->name);
        return false;
    }
    for (int i = 0; i < i2c->address_count; ++i) {
        if (i2c_master_probe(bus, i2c->addresses[i], PROBE_MS) != ESP_OK) continue;
        ahtxx_config_t config = {.i2c_address = i2c->addresses[i], .i2c_clock_speed = i2c->hz, .sensor_type = type};
        esp_err_t      err    = ahtxx_init(bus, &config, &entry->ahtxx->handle);
        if (err != ESP_OK) {
            ESP_LOGE(TAG, "ahtxx_init: %s at 0x%02x: %s", entry->name, i2c->addresses[i], esp_err_to_name(err));
            return false;
        }
        return true;
    }
    ESP_LOGE(TAG, "i2c_master_probe: %s answers at none of its %d addresses on port %d", entry->name, i2c->address_count, i2c->port);
    return false;
}

bool board_glue_sensor_aht10_start(int index, const struct board_sensor_entry *entry)
{
    (void)index;
    return ahtxx_start(entry, AHTXX_AHT10);
}

bool board_glue_sensor_aht20_start(int index, const struct board_sensor_entry *entry)
{
    (void)index;
    return ahtxx_start(entry, AHTXX_AHT20);
}

/* The handle of a started sensor whose entry the start function of its chip names. */
static ahtxx_handle_t handle_of(const board_sensor_t *sensor, bool (*start)(int, const struct board_sensor_entry *))
{
    if (!sensor || sensor->index < 0 || sensor->index >= board_sensor_table.count || !board_sensor_table.started[sensor->index]) return NULL;
    const struct board_sensor_entry *entry = &board_sensor_table.entries[sensor->index];
    return entry->start == start ? entry->ahtxx->handle : NULL;
}

ahtxx_handle_t board_aht10(const board_sensor_t *sensor)
{
    return handle_of(sensor, board_glue_sensor_aht10_start);
}

ahtxx_handle_t board_aht20(const board_sensor_t *sensor)
{
    return handle_of(sensor, board_glue_sensor_aht20_start);
}
