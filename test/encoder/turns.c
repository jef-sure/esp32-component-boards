/* src/board_encoder.c over lines moved here: what board_encoder_steps gives for turns, bounces and stops between detents.
 * tools/check_format.py builds and runs it. */
#include <stdio.h>

#include "board_glue.h"
#include "driver/gpio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

enum
{
    FIRST  = 4,
    SECOND = 42,
    PINS   = 64
};

static int        level[PINS], handlers, wrong;
static gpio_isr_t handler[PINS];
static void      *handler_arg[PINS];

int gpio_config(const gpio_config_t *c)
{
    return c->intr_type == GPIO_INTR_ANYEDGE && c->pin_bit_mask == (1ULL << FIRST | 1ULL << SECOND) ? ESP_OK : ESP_ERR_INVALID_STATE;
}
int gpio_get_level(gpio_num_t n)
{
    return level[n];
}
int gpio_install_isr_service(int flags)
{
    return ESP_ERR_INVALID_STATE; /* installed by the program */
}
int gpio_isr_handler_add(gpio_num_t n, gpio_isr_t f, void *arg)
{
    handler[n]     = f;
    handler_arg[n] = arg;
    ++handlers;
    return ESP_OK;
}
int gpio_isr_handler_remove(gpio_num_t n)
{
    handler[n] = NULL;
    return ESP_OK;
}
const char *esp_err_to_name(esp_err_t err)
{
    return "an error";
}
void taskENTER_CRITICAL(portMUX_TYPE *mux)
{
}
void taskEXIT_CRITICAL(portMUX_TYPE *mux)
{
}

static struct board_encoder_state       states[2];
static const struct board_encoder_entry entries[] = {
    {.name = "two",  .first = FIRST, .second = SECOND, .quarters = 2, .state = &states[0]},
    {.name = "four", .first = FIRST, .second = SECOND, .quarters = 4, .state = &states[1]}
};
const struct board_encoder_table board_encoder_table = {.entries = entries, .count = 2};

static void flip(int pin)
{
    level[pin] = !level[pin];
    handler[pin](handler_arg[pin]);
}

/* quarters of a period, clockwise plus: the first line changes when both are the same */
static void turn(int quarters)
{
    for (; quarters > 0; --quarters)
        flip(level[FIRST] == level[SECOND] ? FIRST : SECOND);
    for (; quarters < 0; ++quarters)
        flip(level[FIRST] == level[SECOND] ? SECOND : FIRST);
}

static void fail(const char *what)
{
    printf("%s\n", what);
    ++wrong;
}

/* the knob turned by so many quarters, then the steps it gives */
static void turned(const char *what, int index, int quarters, int wanted)
{
    int steps = 0;
    turn(quarters);
    if (!board_encoder_steps(index, &steps) || steps != wanted) {
        printf("%d steps, not %d: ", steps, wanted);
        fail(what);
    }
}

int main(void)
{
    int steps     = 7;
    level[FIRST]  = 1;
    level[SECOND] = 1;
    if (board_encoder_count() != 2) fail("not two knobs");
    if (board_encoder_steps(2, &steps) || board_encoder_steps(-1, &steps) || board_encoder_steps(0, NULL) || steps != 7)
        fail("a knob that is not there");
    turned("the first call", 0, 0, 0);
    turned("a second call", 0, 0, 0);
    if (handlers != 2) fail("not two handlers");
    turned("a detent clockwise", 0, 2, 1);
    turned("a detent back", 0, -2, -1);
    turned("a turn while the program was busy", 0, 60, 30);
    turned("a turn back", 0, -60, -30);
    turned("half a detent", 0, 1, 0);
    turned("the other half", 0, 1, 1);
    turned("half a detent again", 0, 1, 0);
    turned("and back", 0, -1, 0);
    turn(1);
    for (int i = 0; i < 18; ++i)
        flip(SECOND);
    turned("a detent with bounces", 0, 1, 1);
    turned("nothing after it", 0, 0, 0);
    level[FIRST] = !level[FIRST]; /* both lines before the interrupt ran */
    flip(SECOND);
    turned("both lines at once", 0, 0, 0);
    turned("a detent after that", 0, 2, 1);
    turned("the first call of the other", 1, 0, 0);
    turned("a period", 1, 4, 1);
    turned("three quarters back", 1, -3, 0);
    turned("the fourth", 1, -1, -1);
    printf("%d wrong\n", wrong);
    return wrong != 0;
}
