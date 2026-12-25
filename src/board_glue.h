#pragma once

/*
 * The inside of the boards: the contract between the core (src/), the adapters of the libraries
 * (adapters/) and the glue of the chosen board (boards/<board>/<board>.c, made by
 * tools/boards_gen.py from catalog/boards/<board>/board.json). It names no library. Not for a
 * program: boards.h is; this is how a board is brought in. The glue gives the data as tables and
 * the functions of the parts it starts; src/ reads the tables, and a part the board has not is a
 * function of src/ returning false, so that the contract of boards.h holds at link on every board.
 * With no board chosen, src/board_none.c gives the tables, all empty.
 */
#include "board_version.h"
#include "boards.h"

#include "driver/i2c_master.h"

#ifdef __cplusplus
extern "C" {
#endif

/* What the board is: given by its glue (board_data), handed out by board_info(). */
struct board_data {
    const char *name;   /* the board's directory name, as the data names it */
    const char *title;  /* what the menu of the configuration shows */
    const char *target; /* the chip of the board: esp32, esp32s3, esp32p4, esp32c3, esp32c6 */
};
extern const struct board_data board_data;

/* The pins of an I2C bus of the board on a port, from the data of the board: NULL when it has none there. */
struct board_i2c_pins {
    int port, sda, scl;
};
struct board_i2c_table {
    const struct board_i2c_pins *buses;
    size_t                       count;
};
extern const struct board_i2c_table board_i2c_table; /* given by the glue of the board */
const struct board_i2c_pins *board_i2c_pins(int port);

/*
 * The I2C master of the board on a port, made once and kept, shared by whoever needs it: the touch
 * panel, the codec, a character display module, the program. NULL when the board has no I2C there.
 */
i2c_master_bus_handle_t board_glue_i2c(int port);

/* The firmware of the touch panel the program gave with board_touch_firmware_set; false when it gave none. */
bool board_glue_touch_firmware(const uint8_t **start, size_t *size);

/* Sets up an SPI host once, with DMA: a touch panel on it, a display sharing it. */
bool board_glue_spi_host(const struct board_spi_bus *bus);

/* A touch panel as its data says, for whatever drives it. x_max and y_max are counts: the data's largest coordinate plus one. */
struct board_touch_panel {
    int x_max, y_max;
    int rst, irq;  /* GPIO_NUM_NC when not wired */
    int i2c_port;  /* the port of its I2C bus; -1 for a panel on SPI */
    int fingers;
    int reports_hz; /* how many times a second the chip has new points; 0: read it at any pace */
};

/* The data of each kind of touch panel, defined by its adapter. */
struct board_touch_gt911;
struct board_touch_spi;
struct board_touch_i2c;
struct board_touch_gsl3680;

/*
 * The touch panels of the board: the glue gives the table, src/board_touch.c starts them on demand. start is
 * the function of the adapter of the panel's kind, and of the fields below it reads the one of that kind.
 */
struct board_touch_entry {
    const char *name;
    const char *over; /* the display it covers */
    bool (*start)(int index, const struct board_touch_entry *entry, const struct board_display *display, struct board_touch *out);
    const struct board_touch_gt911   *gt911;
    const struct board_touch_spi     *esp_lcd_touch;
    const struct board_touch_i2c     *esp_lcd_touch_i2c;
    const struct board_touch_gsl3680 *gsl3680;
};
struct board_touch_table {
    const struct board_touch_entry *entries;
    struct board_touch             *started; /* one for each */
    int                             count;
};
extern const struct board_touch_table board_touch_table;

/*
 * The port expanders of the board: the glue gives the table, src/board_expander.c starts each on demand. start is the
 * function of the adapter of the expander's chip: it returns the calls that set and read a line, NULL when it failed.
 */
struct board_expander_entry;
struct board_expander_calls {
    esp_err_t (*set)(const struct board_expander_entry *entry, int bit, int level);
    esp_err_t (*get)(const struct board_expander_entry *entry, int bit, int *level);
};
struct board_expander_pcf8574; /* what the adapter of a PCF8574 keeps of one it started */
struct board_expander_entry {
    const char *name;
    int         i2c_port;
    uint16_t    address;
    uint32_t    hz;
    const struct board_expander_calls *(*start)(const struct board_expander_entry *entry);
    struct board_expander_pcf8574 *pcf8574;
};
struct board_expander_table {
    const struct board_expander_entry  *entries;
    const struct board_expander_calls **calls; /* one for each, NULL until started */
    int                                 count;
};
/* Empty and weak in src/board_expander.c: the glue of a board with no line through an expander has none. */
extern const struct board_expander_table board_expander_table;

/* A line through a port expander: the expander's place in the table and the bit. */
struct board_expander_line {
    int expander, bit;
};
/* Each starts the expander if it is not, and logs its error. */
esp_err_t board_glue_expander_set(const struct board_expander_line *line, int level);
esp_err_t board_glue_expander_get(const struct board_expander_line *line, int *level);

/* The buttons of the board. */
struct board_button_entry {
    const char                       *name;
    int                               pin;
    bool                              active_low;
    bool                              ethernet_line; /* a line of the Ethernet too: the button is there only while the Ethernet is off */
    const struct board_expander_line *through;       /* the button is on a port expander, and pin is not used; NULL: on a GPIO */
};
struct board_button_table {
    const struct board_button_entry *entries;
    int                              count;
};
extern const struct board_button_table board_button_table;

/* The knobs of the board. */
struct board_encoder_state {
    volatile int32_t position; /* quarters of a period since the start, clockwise plus: the interrupt counts them */
    int32_t          taken;    /* those already given to the program as steps */
    uint8_t          lines;    /* the levels at the last change, first << 1 | second */
    bool             started;
};
struct board_encoder_entry {
    const char                 *name;
    int                         first, second; /* the lines: first changes before second when the knob turns clockwise */
    int                         quarters;      /* so many changes of the lines make a step */
    struct board_encoder_state *state;
};
struct board_encoder_table {
    const struct board_encoder_entry *entries;
    int                               count;
};
/* Empty and weak in src/board_encoder.c: the glue of a board with no knob has none. */
extern const struct board_encoder_table board_encoder_table;

/* The radio beside the chip, as an ESP32-C6 is beside an ESP32-P4: the adapter of its library starts it. */
struct board_radio_entry {
    const char *name;
    bool        update; /* its firmware is the component's to set: the flash step keeps it at the version of the build */
    bool (*start)(const struct board_radio_entry *entry);
};
struct board_radio_table {
    const struct board_radio_entry *entries;
    int                             count;
    bool                            off; /* the board has a radio, and CONFIG_BOARD_RADIO leaves it out of the build */
};
extern const struct board_radio_table board_radio_table;

/* A line of supply the chip switches, as the enable of a regulator: on before the first part it feeds starts, the lines
 * in the order of the data of the board, each followed by its wait. */
struct board_power_line {
    int                gpio;
    int                level;    /* the level that turns it on */
    int                delay_ms; /* the wait after it is on */
    const char *const *feeds;    /* the parts it feeds, through the lines that take from it as well */
    int                feeds_count;
    const struct board_expander_line *through; /* the line is on a port expander, and gpio is not used; NULL: on a GPIO */
};
struct board_power_table {
    const struct board_power_line *lines;
    int                            count;
    bool                          *on;
};
/* Empty and weak in src/board_power.c: the glue of a board with no line of supply to switch has none. */
extern const struct board_power_table board_power_table;

/* A reset line on a port expander, which the library of a part cannot pulse itself. A line of several parts is pulsed once,
 * when all of them have their supply. */
struct board_reset_line {
    struct board_expander_line through;
    int                        level;   /* the level of the reset */
    int                        hold_ms;
    int                        after_ms; /* the wait before the first command */
    const char *const         *parts;
    int                        parts_count;
};
struct board_reset_table {
    const struct board_reset_line *lines;
    int                            count;
    bool                          *done;
};
/* Empty and weak in src/board_power.c, as board_power_table. */
extern const struct board_reset_table board_reset_table;

/* Turns on the lines of supply that feed the part and pulses its reset, each once; false when a line could not be set. */
bool board_glue_ready_for(const char *part);

/* The Ethernet of the board: the adapter of its library starts the PHY and makes its interface of esp_netif. */
struct board_ethernet_emac; /* the data of the kind emac, defined by its adapter */
struct esp_netif_obj;
struct board_ethernet_entry {
    const char *name;
    bool (*start)(const struct board_ethernet_entry *entry, struct esp_netif_obj **netif);
    const struct board_ethernet_emac *emac;
};
struct board_ethernet_table {
    const struct board_ethernet_entry *entries;
    int                                count;
};
/* Empty and weak in src/board_ethernet_none.c: the glue of a board made before the component started Ethernet has none. */
extern const struct board_ethernet_table board_ethernet_table;
/* True once board_ethernet_start started one: a button on a line of the Ethernet is gone then. */
extern bool board_glue_ethernet_on;

/*
 * The sensors of the board: the glue gives the table, src/board_sensor.c starts each on demand. start is the function
 * of the adapter of the sensor's chip; NULL when no adapter starts that chip, and the sensor is only described.
 */
/* Where a sensor on I2C is, from the data: what an adapter of a library on I2C needs to find it. */
struct board_sensor_i2c {
    int             port;
    const uint16_t *addresses; /* to try in this order: the data's address, or the addresses its pads give */
    int             address_count;
    uint32_t        hz;
};
struct board_sensor_ahtxx;  /* what the adapter of k0i05/esp_ahtxx keeps of a sensor it started */
struct board_sensor_bme280; /* of espressif/bme280 */
struct board_sensor_bmp280; /* of k0i05/esp_bmp280 */
struct board_sensor_mpu6050; /* of k0i05/esp_mpu6050 */
struct board_sensor_entry {
    const char                    *name;
    const char                    *chip;  /* NULL for a part without one */
    const char *const             *roles; /* "humidity", "air.co2": the roles it fills, NULL at the end */
    bool (*start)(int index, const struct board_sensor_entry *entry);
    const struct board_sensor_i2c *i2c;   /* NULL for a sensor on another bus */
    struct board_sensor_ahtxx     *ahtxx;
    struct board_sensor_bme280    *bme280;
    struct board_sensor_bmp280    *bmp280;
    struct board_sensor_mpu6050   *mpu6050;
};
struct board_sensor_table {
    const struct board_sensor_entry *entries;
    bool                            *started; /* one for each */
    int                              count;
};
/* Empty and weak in src/board_sensor_none.c: the glue of a board made before the component started sensors has none. */
extern const struct board_sensor_table board_sensor_table;

/*
 * One I2S bus of the board, as its data names it ("i2s0" is the chip's I2S0): its port and
 * its lines; a codec streams over it (the din line may be unused: nothing listens).
 */
struct board_i2s_bus {
    int port; /* the port of the chip the name claims */
    int mclk, bclk, ws, dout; /* mclk is GPIO_NUM_NC for an amplifier without one */
    int din; /* GPIO_NUM_NC when nothing listens */
};

enum { BOARD_SOUND_FRAMES = 256 }; /* samples a write */

/* What a kind of sound gives the task of src/board_sound.c. */
struct board_sound_output {
    const char *name; /* the call behind write, for the log */
    esp_err_t (*write)(int16_t *samples, size_t count); /* waits for the hardware, which sets the pace */
};
/* Called by an adapter when the hardware of a sound is set up: the task, if the program starts it, writes through output. */
void board_glue_sound_ready(int index, const struct board_sound_output *output);

/* The data of each kind of sound, defined by its adapter. */
struct board_sound_es8311;
struct board_sound_dac;

/*
 * The sound outputs of the board: the glue gives the table, src/board_sound.c sets each up and runs its task on
 * demand. init is the function of the adapter of the output's kind: it sets the hardware up from the field of its
 * kind and calls board_glue_sound_ready.
 */
/* The enable line of an amplifier on I2S, high for on, as CTRL of an NS4168. */
struct board_sound_i2s_amp {
    int pa;
};
struct board_sound_entry {
    const char *name;
    uint32_t    rate;
    int         mixer_volume; /* percent of full scale, heard comfortable on the board; 0 when the data has none */
    bool (*init)(int index, const struct board_sound_entry *entry);
    const struct board_sound_es8311 *es8311;
    const struct board_i2s_bus      *i2s; /* an amplifier on I2S */
    const struct board_sound_dac    *dac;
    const struct board_sound_i2s_amp *amp; /* the enable line of that amplifier; NULL when it has none */
};
struct QueueDefinition; /* the tag of SemaphoreHandle_t of FreeRTOS */
struct board_sound_stream {
    const struct board_sound_output *output; /* NULL until the hardware is set up */
    board_sound_source_t             source;
    void                            *ctx; /* given back to source */
    uint32_t                         rate;
    bool                             running; /* its task started */
    struct QueueDefinition          *busy;    /* held by the task while it is in source: a SemaphoreHandle_t */
    int16_t                          samples[BOARD_SOUND_FRAMES];
};
struct board_sound_table {
    const struct board_sound_entry *entries;
    struct board_sound_stream      *streams; /* one for each */
    int                             count;
};
extern const struct board_sound_table board_sound_table;

/*
 * A number of a bus of the board, by its name and the number's own name: every bus the
 * data wires, the kinds this component sets up itself and the kinds it only keeps (an
 * sdio of a radio beside the chip). A program that sets its own hardware up takes the
 * board's wiring from here instead of copying pins.
 */
struct board_bus_field {
    const char *bus;   /* "spi.spi2", "sdio.sdio0" */
    const char *field; /* "mosi", "clk", "hz": a number the bus carries */
    long        value;
};
struct board_bus_table {
    const struct board_bus_field *fields;
    size_t                        count;
};
extern const struct board_bus_table board_bus_table; /* given by the glue of the board */

/* The SPI buses open to the program's devices (a host with only a display on it is not one), and the hosts any bus of the board claims. */
struct board_spi_table {
    const struct board_spi_bus *const *buses;
    size_t                             count;
    const int                         *taken;
    size_t                             taken_count;
};
extern const struct board_spi_table board_spi_table; /* given by the glue of the board */

#ifdef __cplusplus
}
#endif
