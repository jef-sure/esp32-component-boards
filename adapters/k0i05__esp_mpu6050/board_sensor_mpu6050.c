/*
 * An MPU-6050 of k0i05/esp_mpu6050 on the I2C master of the board. The addresses of the data are probed first and
 * mpu6050_init runs once, at the one that answers. It starts with no interrupt line: the default config of the library
 * leaves it at GPIO0, which a program sets with mpu6050_configure_interrupts when it wires INT.
 */
#include "board_sensor_mpu6050.h"

#include "esp_log.h"

static const char *TAG = "board";

enum { PROBE_MS = 50 };

bool board_glue_sensor_mpu6050_start(int index, const struct board_sensor_entry *entry)
{
    (void)index;
    const struct board_sensor_i2c *i2c = entry->i2c;
    i2c_master_bus_handle_t        bus = board_glue_i2c(i2c->port);
    if (!bus) {
        ESP_LOGE(TAG, "board_glue_i2c: no I2C bus on port %d for %s", i2c->port, entry->name);
        return false;
    }
    for (int i = 0; i < i2c->address_count; ++i) {
        if (i2c_master_probe(bus, i2c->addresses[i], PROBE_MS) != ESP_OK) continue;
        mpu6050_config_t config = I2C_MPU6050_CONFIG_DEFAULT;
        config.i2c_address      = i2c->addresses[i];
        config.i2c_clock_speed  = i2c->hz;
        config.irq_io_num       = GPIO_NUM_NC;
        esp_err_t err           = mpu6050_init(bus, &config, &entry->mpu6050->handle);
        if (err != ESP_OK) {
            ESP_LOGE(TAG, "mpu6050_init: %s at 0x%02x: %s", entry->name, i2c->addresses[i], esp_err_to_name(err));
            return false;
        }
        return true;
    }
    ESP_LOGE(TAG, "i2c_master_probe: %s answers at none of its %d addresses on port %d", entry->name, i2c->address_count, i2c->port);
    return false;
}

mpu6050_handle_t board_mpu6050(const board_sensor_t *sensor)
{
    if (!sensor || sensor->index < 0 || sensor->index >= board_sensor_table.count || !board_sensor_table.started[sensor->index]) return NULL;
    const struct board_sensor_entry *entry = &board_sensor_table.entries[sensor->index];
    return entry->start == board_glue_sensor_mpu6050_start ? entry->mpu6050->handle : NULL;
}
