/*
 * A BME280 of espressif/bme280 on the I2C master of the board. The library talks through espressif/i2c_bus, which takes
 * the master a port already has: the adapter makes that i2c_bus once a port and never deletes it, as deleting the last
 * one would take the board's bus away. The addresses of the data are probed first, so the library meets only a chip.
 */
#include "board_sensor_bme280.h"

#include "esp_log.h"

static const char *TAG = "board";

enum { PROBE_MS = 50 };

static i2c_bus_handle_t buses[I2C_NUM_MAX];

static i2c_bus_handle_t bus_of(const struct board_sensor_i2c *i2c)
{
    if (buses[i2c->port]) return buses[i2c->port];
    const struct board_i2c_pins *pins = board_i2c_pins(i2c->port);
    i2c_config_t                 config = {.mode = I2C_MODE_MASTER, .sda_io_num = pins->sda, .scl_io_num = pins->scl, .master.clk_speed = i2c->hz};
    buses[i2c->port]                    = i2c_bus_create(i2c->port, &config);
    return buses[i2c->port];
}

bool board_glue_sensor_bme280_start(int index, const struct board_sensor_entry *entry)
{
    (void)index;
    const struct board_sensor_i2c *i2c    = entry->i2c;
    i2c_master_bus_handle_t        master = board_glue_i2c(i2c->port);
    if (!master) {
        ESP_LOGE(TAG, "board_glue_i2c: no I2C bus on port %d for %s", i2c->port, entry->name);
        return false;
    }
    for (int i = 0; i < i2c->address_count; ++i) {
        if (i2c_master_probe(master, i2c->addresses[i], PROBE_MS) != ESP_OK) continue;
        i2c_bus_handle_t bus = bus_of(i2c);
        if (!bus) {
            ESP_LOGE(TAG, "i2c_bus_create: port %d for %s", i2c->port, entry->name);
            return false;
        }
        bme280_handle_t sensor = bme280_create(bus, i2c->addresses[i]);
        if (!sensor) {
            ESP_LOGE(TAG, "bme280_create: %s at 0x%02x", entry->name, i2c->addresses[i]);
            return false;
        }
        esp_err_t err = bme280_default_init(sensor);
        if (err != ESP_OK) {
            ESP_LOGE(TAG, "bme280_default_init: %s at 0x%02x: %s (a BMP280 answers there too, and is refused)", entry->name, i2c->addresses[i],
                     esp_err_to_name(err));
            bme280_delete(&sensor);
            return false;
        }
        entry->bme280->handle = sensor;
        return true;
    }
    ESP_LOGE(TAG, "i2c_master_probe: %s answers at none of its %d addresses on port %d", entry->name, i2c->address_count, i2c->port);
    return false;
}

bme280_handle_t board_bme280(const board_sensor_t *sensor)
{
    if (!sensor || sensor->index < 0 || sensor->index >= board_sensor_table.count || !board_sensor_table.started[sensor->index]) return NULL;
    const struct board_sensor_entry *entry = &board_sensor_table.entries[sensor->index];
    return entry->start == board_glue_sensor_bme280_start ? entry->bme280->handle : NULL;
}
