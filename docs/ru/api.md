# API: boards.h

`#include "boards.h"`. Каждая функция ниже существует на каждой плате. Имена `board_`,
`boards_`, `BOARD_` и `CONFIG_BOARD_` принадлежат компоненту: программа или библиотека
поверх него называет своё иначе. Функция
для части, которой у платы нет, возвращает `false` (или `NULL`) и не трогает свой
выход; программе не нужен `#if` на плату. `boards.h` не называет ни одной библиотеки:
он даёт размеры, миллиметры и ориентацию. Дескрипторы библиотеки даёт заголовок её
адаптера, и дальше программа использует эту библиотеку напрямую: `boards_dgx.h`,
`boards_dgx_di.h`, `boards_dgx_ui.h`, `boards_hd44780.h`. Такой заголовок — для платы, у которой эта часть есть:
программа, которая собирается и для плат без неё, включает `boards_dgx.h` под
`#if CONFIG_BOARD_DISPLAY_GRAPHICS`, а `boards_dgx_di.h` — под `#if CONFIG_BOARD_TOUCH`, как
`examples/hello_board`, а на плате без этой части заголовок останавливает сборку и говорит
почему. У каждой публичной структуры есть typedef
с окончанием `_t`, например `board_display_t`; тег остаётся, чтобы заголовок
программы мог объявить её заранее (`struct board_display;`).

Программа сначала запускает все части платы — дисплей, тач, свои устройства SPI — и только потом работает с ними. На
ESP32 один DMA обслуживает оба хоста SPI, а `spi_bus_initialize` любого хоста его сбрасывает: передача, которая в это
время идёт по другому хосту, ломается — картинка на дисплей, блок карты SD, данные своего устройства. Заметнее всего
это на дисплее: тач на своём хосте, запущенный после рисования, оставляет конец картинки неверным. Клей платы на ESP32
говорит об этом у таблицы шин SPI.

## Что это за плата

```c
typedef struct board_info { const char *name, *title, *target; } board_info_t;
const board_info_t *board_info(void);
```

`name` — каталог в `catalog/boards/` (`"cyd_s028r"`), `title` — то, что показывало
меню, `target` — чип, как его называет `CONFIG_IDF_TARGET` (`"esp32"`, `"esp32s3"`, `"esp32p4"`, `"esp32c3"`). Для лога и для
страницы настроек, а не для того, чтобы решать, что делать: вместо этого
спрашивайте по роду.

## Графический дисплей

```c
typedef struct board_display {
    int   width, height; /* as shown, in pixels */
    int   mm_w, mm_h;    /* as shown, in millimetres; 0 when the data has no size */
    int   dir_x, dir_y;  /* BOARD_DIR_FORWARD: left to right, top to bottom; BOARD_DIR_BACKWARD: the other way */
    bool  swap_xy;
    const char *name; /* its name in the data, for the log */
    int   index;      /* its place among the displays of the board */
} board_display_t;
int  board_display_count(void);
bool board_display_init(board_display_t *out);
bool board_display_init_at(int index, board_display_t *out);
bool board_display_orientation(board_display_t *display, int dir_x, int dir_y, bool swap_xy);
```

Дисплеев на плате может быть несколько. `board_display_init` запускает основной,
`board_display_init_at` принимает его номер, 0 — основной. Повторный вызов отдаёт тот
же дисплей. У дисплеев, которые данные объединяют в один экран (`display_groups`), есть
свой номер: запуск по нему поднимает оба и отдаёт один широкий экран. Такой экран не
поворачивается: `board_display_orientation` возвращает `false`, а у каждого из двух
остаётся своя ориентация. `board_touch_start` принимает дисплей под тачем,
и возвращает `false` для другого.

`board_display_init` поднимает панель с включённой подсветкой, ориентированную
так, как показывает плата (`controls.orientation.start` дисплея в данных), и заполняет
`*out`. Дескрипторы DGX лежат в `boards_dgx.h`:

```c
dgx_screen_t        *board_dgx_screen(const board_display_t *display);
dgx_bus_protocols_t *board_dgx_bus(const board_display_t *display);
```

На экране рисует `dgx_draw.h`. Шина нужна для того, что знает только она: на
MIPI-DSI это `dgx_dsi_frame_us()`, чтобы задавать темп рисования по кадрам панели, и
`dgx_dsi_bench()` / `dgx_dsi_tune()`, чтобы измерить плату один раз и сохранить числа
(см. [calibration.md](calibration.md)). Для дисплеев, показанных одним экраном, и для окна
компьютера `board_dgx_bus` возвращает `NULL`.

`board_display_orientation` поворачивает дисплей: вызывает собственную функцию
ориентации драйвера панели с этими значениями и обновляет `width`, `height`,
`mm_w`, `mm_h`, `dir_x`, `dir_y`, `swap_xy`. Чтобы показать плату другой
стороной вверх, переверните оба направления относительно того, что оставила
инициализация:

```c
board_display_orientation(&display, -display.dir_x, -display.dir_y, display.swap_xy);
```

Миллиметры — это измеренный размер картинки в том виде, как она показана: жесты DGX-DI и шрифты
DGX используют их, чтобы сантиметр был сантиметром на каждой плате.

## Символьный дисплей

```c
typedef struct board_character_display { int cols, rows; } board_character_display_t;
bool board_character_display_init(board_character_display_t *out);
```

HD44780, который есть у платы, или который приносит модуль: 2004 на переходнике
PCF8574 по I2C или голый по GPIO. Дисплей настроен, очищен, его подсветка включена,
если её переключает переходник. `board_hd44780(&lcd)` из
`boards_hd44780.h` даёт `hd44780_t *` для `lcd_set_cursor`, `lcd_write_str` и
остального из `hd44780.h`. hd44780 компонуется только когда он есть в сборке
(`CONFIG_BOARD_DISPLAY_HD44780`), поэтому в программе, работающей на платах без него,
подключайте заголовок под этим символом.

## Тач-панель

```c
typedef struct board_touch { int fingers; int x_max, y_max; const char *name; int index; } board_touch_t;
int  board_touch_count(void);
bool board_touch_start(const board_display_t *display, board_touch_t *out);
bool board_touch_start_at(int index, const board_display_t *display, board_touch_t *out);
```

Настраивает панель под дисплеем, полученным раньше, с измеренной калибровкой платы.
`board_touch_start` берёт первую панель над этим дисплеем, `board_touch_start_at` — панель по
её месту. Повторный вызов даёт ту же панель. `out` может быть `NULL`. Устройство и указатель на
нём даёт `boards_dgx_di.h`:

```c
dgx_di_device_t  *board_dgx_di_device(const board_touch_t *touch);
dgx_di_pointer_t *board_dgx_di_pointer(const board_touch_t *touch);
```

Указатель следует за ориентацией дисплея: после `board_display_orientation` его
координаты — координаты дисплея в его нынешней ориентации. Задача, которая его
читает, — дело программы:

```c
#include "boards_dgx_di.h"
board_touch_t touch;
board_touch_start(&display, &touch);
dgx_di_pointer_t *pointer = board_dgx_di_pointer(&touch);
for (;;) {
    dgx_di_pointer_read(pointer, now_ms);
    int x, y;
    if (dgx_di_pointer_first(pointer, &x, &y)) { /* the first finger, in pixels of the display */ }
    vTaskDelay(pdMS_TO_TICKS(10));
}
```

Предупреждения в логе называют вызов, который отверг калибровку из данных: диапазон панели не тот, что в
данных, `dgx_di_calibration_make` находит точки, которые не охватывают дисплей, или
`dgx_di_pointer_calibrate` находит, что она измерена на другом размере дисплея; *a placeholder, not
measured* означает, что в данных стоит `"measured": false`. Тач работает в каждом случае, только неточно.

```c
void board_touch_firmware_set(const uint8_t *start, size_t size);
```

Прошивка панели, которая не хранит своей (GSL3680 10,1-дюймовой Guition):
программа, встраивающая её, передаёт байты здесь, до `board_touch_start`. Без этого
тач такой платы выключен. См. [touch-firmware.md](touch-firmware.md).

## Страницы dgx-ui

```c
#include "boards_dgx_ui.h"
bool board_dgx_ui_run(const dgx_ui_run_t *run);
```

Цикл [dgx-ui](https://github.com/jef-sure/esp32-component-dgx-ui), `dgx_ui_run()` из его `dgx_ui_run.h`, на дисплее
и таче платы: запускает дисплей, затем тач до первой картинки и в копии `run` задаёт экран, указатель тача и размер
дисплея в миллиметрах. Остальное в `run` — программы: её страница, внешний вид, тикеры и обработчики. Указатель, который
дала программа, остаётся. Возвращает `false`, если дисплей не запустился или цикл ничего не запустил, иначе — когда
`message()` программы заканчивает цикл; цикл работает в вызвавшей задаче.

```c
#include "boards_dgx_ui.h"
#include "home.h"  /* сделан dgx_ui_tree(): home_add() */
#include "night.h" /* сделан dgx_ui_appearance(): night_appearance */

void app_main(void)
{
    board_dgx_ui_run(&(dgx_ui_run_t){.appearance = &night_appearance, .page = home_add});
}
```

Заголовок нужен только программе: она сама называет `jef-sure/dgx-ui` в своём манифесте, 0.1.13 или новее, где есть
`dgx_ui_run.h`, а boards зависимости на него не добавляет. Он для платы с графическим дисплеем. Пример
`jef-sure/boards:hello_ui` — проект из одной страницы, сделанный так, часы; проект dgx-ui начинают с него.

## Звук

```c
typedef struct board_sound { uint32_t rate; int mixer_volume; const char *name; int index; } board_sound_t;
typedef void (*board_sound_source_t)(void *ctx, int16_t *samples, size_t count);
int  board_sound_count(void);
bool board_sound_init(board_sound_t *out);
bool board_sound_init_at(int index, board_sound_t *out);
bool board_sound_start(board_sound_source_t source, void *ctx, uint32_t *rate_out);
bool board_sound_start_at(int index, board_sound_source_t source, void *ctx, uint32_t *rate_out);
void board_sound_source(board_sound_source_t source, void *ctx);
void board_sound_source_at(int index, board_sound_source_t source, void *ctx);
bool board_sound_volume_keep(int percent);
bool board_sound_volume_keep_at(int index, int percent);
```

Функции без `_at` относятся к первому выходу.

`board_sound_init` настраивает кодек, усилитель или ЦАП и возвращает частоту и
`mixer_volume` — уровень сэмплов в процентах от полной шкалы, с которого начинает микшер
программы. Это уровень, выбранный человеком последним: его хранит в NVS
`board_sound_volume_keep` (от 1 до 100; false, если NVS не поднимается). Если такого нет —
уровень из данных платы, при котором её динамик звучит удобно на слух, иначе 0. Насколько
громко — зависит от помещения и от того, кто рядом, поэтому данные дают только первый.
Компонент сам поднимает NVS, если программа этого не сделала, а раздел, который NVS не
может взять как есть, оставляет программе стереть. А
заголовок адаптера даёт дескриптор библиотеки: `board_esp_codec_dev()` в
`boards_esp_codec_dev.h` (ES8311: запись через `esp_codec_dev_write`, громкость
через `esp_codec_dev_set_out_vol`), `board_i2s_channel()` в
`boards_esp_driver_i2s.h` (усилитель на I2S), `board_dac_continuous()` в
`boards_esp_driver_dac.h` (ЦАП ESP32, 8 бит на сэмпл). Программа со своим
микшером пишет туда сама и `board_sound_start` не вызывает.

`board_sound_start` делает ту же настройку и запускает задачу, которая
просит у `source` следующие `count` сэмплов, 16-битных моно с частотой
`*rate_out`, и отправляет их; `ctx` возвращается в `source` при каждом вызове,
например микшер программы, из которого она заполняет сэмплы; записи блокируются на железе, которое и задаёт
темп. `source` может быть `NULL` для тишины и быть задан позже через
`board_sound_source`, которая возвращается, когда задача вышла из прежнего источника:
тогда его контекст можно освободить, а источник может сменить сам себя. Задача
работает, пока не остановится прошивка, на стеке в `CONFIG_BOARD_SOUND_TASK_STACK`
байт (по умолчанию 3072; *Boards → Stack of the task of the sound*): источнику, который
пишет в лог или держит свой буфер, нужно больше. Повторный вызов любой из двух функций
возвращает тот же звук, из любой задачи. Микшер и формат, отличный от 16-битного моно,
— дело программы: здесь железо и его темп, ничего больше.

## Шины

```c
typedef struct board_spi_bus { int host, mosi, miso, sclk; unsigned long hz; } board_spi_bus_t;
const board_spi_bus_t *board_spi_bus(int host);
bool board_spi_taken(int host);
bool board_bus_get(const char *bus, const char *field, long *out);
```

Для программы, добавляющей собственное устройство. `board_spi_bus(SPI3_HOST)`
возвращает пины и скорость шины SPI платы на этом хосте; устройство подключается
к ней со своим `cs`.

`NULL` возвращается, если такой шины нет, а также если на шине только дисплей.
Такую шину настраивает DGX и не отпускает её между рисованиями, поэтому
устройство программы на ней ждало бы шину вечно.

Если на шине дисплея по данным платы есть ещё тач или SD, шину настраивает
компонент, а дисплей подключается к ней через `dgx_spi_init_on_bus()`. Тогда
дисплей занимает шину только на время рисования. Своим устройством можно
пользоваться между рисованиями, но не внутри пакета `dgx_screen_batch_begin()`
в той же задаче: дисплей держит шину до конца пакета.

`board_spi_taken` говорит, занят ли хост какой-либо шиной платы, SPI или QSPI,
так что можно найти свободный хост. `board_bus_get("nfc_in_nfc", "cs", &pin)` даёт линии
устройства, которое компонент не настраивает, по его имени в данных, и шину, на
которой оно стоит: `"host"` (хост SPI, например `SPI3_HOST`, для `board_spi_bus`),
`"port"` (I2C или UART) и `"address"` (7 бит, на I2C, если он есть в данных). Так
программа берёт считыватель без единого пина платы в своём коде:

```c
long host, cs;
const board_spi_bus_t *bus;
if (board_bus_get("nfc_in_nfc", "host", &host) && board_bus_get("nfc_in_nfc", "cs", &cs) && (bus = board_spi_bus((int)host)))
    reader = pn532_spi_init(bus->host, bus->sclk, bus->miso, bus->mosi, cs, 0);
```

`board_bus_get("sdio.sdio0", "clk", &pin)`
читает любое число любой шины, которую называют данные, включая роды, которые
компонент не настраивает. Список линий, например линии данных параллельной камеры, идёт по номерам:
`board_bus_get("dvp.dvp0", "data0", &pin)` — первая.

```c
struct i2c_master_bus_t *board_i2c(int port);   /* i2c_master_bus_handle_t ESP-IDF */
bool board_i2c_taken(int port);
```

`board_i2c(0)` возвращает мастер I2C платы на порту 0. Первый вызов из любой задачи
создаёт его, следующие возвращают тот же мастер, которым пользуются и части платы на
этой шине, например тач или кодек.
Устройство, которое добавляет программа, садится на него через
`i2c_master_bus_add_device`; второй геймпад с тем же адресом — на другой порт.
ESP-IDF допускает один мастер на порт, поэтому программа создаёт свой мастер
только на порту, который `board_i2c_taken` называет свободным. NULL, если на
этом порту у платы нет шины или мастер не создаётся.

## Кнопки

```c
int         board_button_count(void);
const char *board_button_name(int index);
int         board_button_find(const char *name);
bool        board_button(bool *pressed);
bool        board_button_at(int index, bool *pressed);
```

`false`, когда у платы её нет; иначе пин настраивается при первом вызове, а
`*pressed` — его состояние сейчас. Подавление дребезга и удержания — дело
программы.

У кнопки то имя, которое ей дают данные. Кнопка, которой управляют программой, носит имя
кнопки геймпада: `up`, `down`, `left`, `right`, `a`, `b`, `start`, `select`, и программа
спрашивает её по имени: `board_button_find("left")` — её номер или -1, если у платы такой
кнопки нет; тогда программа идёт другим путём, например через тач. На компьютере кнопки —
это клавиши: сначала кнопки показываемой платы (кнопка с именем кнопки геймпада — на её
клавишах, другая — на клавише своей первой буквы, `boot` на B), затем кнопки геймпада:

| имя | клавиши компьютера |
|---|---|
| `up` | W, стрелка вверх |
| `left` | A, стрелка влево |
| `down` | S, стрелка вниз |
| `right` | D, стрелка вправо |
| `a` | пробел, J |
| `b` | K, Backspace |
| `start` | Enter |
| `select` | Tab |

## Ручки

```c
int  board_encoder_count(void);
bool board_encoder_steps(int index, int *steps);
```

`false`, если такой ручки у платы нет или её не удалось настроить; иначе `*steps` — на сколько
шагов её повернули с прошлого вызова, по часовой стрелке с плюсом. Шаг — это один щелчок. Первый
вызов настраивает ручку и даёт 0:

```c
int steps;
if (board_encoder_steps(0, &steps)) volume += steps;
```

Повороты считает прерывание по обеим линиям, поэтому программа, занятая рисованием, не теряет
шагов, а дребезг контакта в сумме даёт ноль. Нажатие ручки — это кнопка платы, у CrowPanel 2.1
она называется `knob`. В окне на компьютере ручки нет.

Первый вызов устанавливает службу прерываний GPIO из ESP-IDF, если её ещё никто не установил.
Программа, которая сама вызывает `gpio_install_isr_service()`, делает это раньше или принимает
ответ `ESP_ERR_INVALID_STATE` как «уже установлена».

## Радио рядом с чипом

```c
bool board_radio_start(void);
```

На плате, у которой Wi-Fi и Bluetooth находятся в чипе рядом, как ESP32-C6 у двух плат на
ESP32-P4: ждёт, пока этот чип ответит, прежде чем программа вызовет `esp_wifi_*` или запустит
Bluetooth. Возвращает `false`, если такого радио на плате нет, программа его не включила
(`CONFIG_BOARD_RADIO=y`) или оно не отвечает; повторный
вызов после `true` возвращает `true`. Если на радио другая версия esp_hosted, чем у программы,
лог называет обе и способ привести радио к версии программы (`BOARD_RADIO_FORCE=1 idf.py flash`).
См. [radio.md](radio.md).

## Ethernet

```c
struct esp_netif_obj;
bool board_ethernet_start(struct esp_netif_obj **netif_out); /* netif_out может быть NULL */
```

На плате с PHY Ethernet рядом с MAC чипа, как IP101 у ESP32-P4-ETH, ESP32-P4-POE-ETH и
JC1060P470C: запускает PHY и MAC через esp_eth из ESP-IDF и делает для них интерфейс esp_netif,
который получает адрес по DHCP. Компонент вызывает `esp_netif_init()` и создаёт цикл событий по
умолчанию, если программа этого ещё не сделала. О связи программа узнаёт по `ETH_EVENT`, об
адресе — по `IP_EVENT_ETH_GOT_IP`; `*netif_out` — это `esp_netif_t` интерфейса. Возвращает
`false`, если такого Ethernet на плате нет или он не запускается; повторный вызов после `true`
возвращает `true` и тот же интерфейс.

Кнопка на линии Ethernet пропадает, когда он запущен: у плат выше BOOT — это GPIO35, TXD1 шины
RMII, и после `board_ethernet_start` вызов `board_button_at` для неё возвращает `false`.
Программа, которая читает кнопку, вызывает его раньше.

PHY работает на общем драйвере PHY из esp_eth, с временами сброса драйвера IP101 из ESP-IDF 5.5:
в ESP-IDF 6 своего драйвера IP101 нет.

## Датчики

```c
typedef struct board_sensor {
    const char *name; /* его имя в данных, для лога */
    const char *chip; /* его чип в catalog/devices; NULL для детали без чипа, как фоторезистор */
    int         index; /* его место среди датчиков платы */
} board_sensor_t;
int  board_sensor_count(void);
int  board_sensor_find(const char *role); /* индекс первого с этой ролью, -1, если такого нет */
bool board_sensor_start(const char *role, board_sensor_t *out); /* первый с этой ролью, который запустился */
bool board_sensor_start_at(int index, board_sensor_t *out);
```

Датчики платы и модулей платы программы: каждая деталь, которая исполняет роль из групп environment и motion файла
`catalog/roles.json` или роль `power_monitor`. Роль называется константой из `boards_roles.h`, его подключает сам
`boards.h`: `BOARD_ROLE_HUMIDITY`, `BOARD_ROLE_AIR_CO2`. Роль без варианта находит и варианты: `BOARD_ROLE_AIR` находит
датчик `air.co2`. Роль с опечаткой не соберётся.

Запуск датчика делает то же, что инициализация его библиотеки: компонент создаёт мастер I2C его порта, находит, на
каком из адресов данных датчик отвечает, и запускает его там. Дальше программа читает датчик через эту библиотеку,
объектом, который даёт заголовок адаптера. Сам компонент ничего не читает: каждая библиотека читает свой чип по-своему
и в своём темпе. Возвращает `false`, если такого датчика нет, он не отвечает или его чип не запускает ни один адаптер:
тогда об этом пишется в лог, а порт, адрес и выводы даёт `board_bus_get`
(`board_bus_get("climate_sensor", "port", &port)`). Повторный вызов после `true` возвращает тот же датчик. На компьютере
датчиков нет: `board_sensor_count()` возвращает 0. Заголовки адаптеров там всё равно есть, с заменой вызовов каждой
библиотеки: замена возвращает `ESP_ERR_NOT_SUPPORTED`, а объекты — `NULL`. Так одна программа без `#if` собирается и для
платы, и для её окна и говорит там, что датчика нет. В замене есть вызовы, которые читают запущенный датчик, но не те,
что его настраивают или обращаются к его регистрам.

```c
#include "boards_esp_ahtxx.h" /* AHT10 и AHT20 через k0i05/esp_ahtxx */

board_sensor_t sensor;
if (board_sensor_start(BOARD_ROLE_HUMIDITY, &sensor)) {
    float temperature, humidity;
    if (ahtxx_get_measurement(board_aht10(&sensor), &temperature, &humidity) == ESP_OK) {
        /* ... */
    }
}
```

| Чип | Библиотека | Заголовок | Объект |
|---|---|---|---|
| AHT10, AHT20 | `k0i05/esp_ahtxx` 1.2.7 | `boards_esp_ahtxx.h` | `board_aht10()`, `board_aht20()`: `ahtxx_handle_t` |
| BME280 | `espressif/bme280` 0.1.1, через `espressif/i2c_bus` | `boards_bme280.h` | `board_bme280()`: `bme280_handle_t`; давление в гПа |
| BMP280 | `k0i05/esp_bmp280` 1.2.7 | `boards_esp_bmp280.h` | `board_bmp280()`: `bmp280_handle_t`; давление в Па |
| MPU-6050 | `k0i05/esp_mpu6050` 1.2.7 | `boards_esp_mpu6050.h` | `board_mpu6050()`: `mpu6050_handle_t`; °/с и g |

Функция объекта возвращает `NULL` для датчика другого чипа или незапущенного. Так AHT10 запустился на модуле AHT10,
подключённом к P3 платы JC3248W535, и измерял через `ahtxx_get_measurement`. У BME280 и BMP280 одинаковые регистры, они
различаются только ID чипа, 0x60 и 0x58, и каждая библиотека отвергает чужой чип: об отказе пишется в лог. Их адаптеры
собраны на ESP-IDF 6.1 и 5.5.5; без подключённого датчика запуск возвращает `false`, а лог говорит, что никто не
отвечает. MPU-6050 ведёт себя так же. Его температура — это температура кристалла, поэтому роли температуры у него нет.

## Что подключать, что компоновать

Компонент компонует библиотеки, которые нужны выбранной плате (DGX, DGX-DI,
hd44780, драйвер тача, esp_codec_dev), и их пути include доходят до программы
через него. Программа, работающая на платах с какой-то частью и без неё,
подключает заголовок адаптера под символом, который говорит, что часть есть:

```c
#if CONFIG_BOARD_DISPLAY_GRAPHICS
#include "boards_dgx.h"
#include "dgx_draw.h"
#endif
#if CONFIG_BOARD_TOUCH
#include "boards_dgx_di.h"
#endif
#if CONFIG_BOARD_DISPLAY_HD44780
#include "boards_hd44780.h"
#endif
#if CONFIG_BOARD_SOUND_ES8311
#include "boards_esp_codec_dev.h"
#endif
#if CONFIG_BOARD_SENSOR_AHTXX
#include "boards_esp_ahtxx.h"
#endif
#if CONFIG_BOARD_SENSOR_BME280
#include "boards_bme280.h"
#endif
#if CONFIG_BOARD_SENSOR_BMP280
#include "boards_esp_bmp280.h"
#endif
#if CONFIG_BOARD_SENSOR_MPU6050
#include "boards_esp_mpu6050.h"
#endif
```

Эти символы — числа, 1 или 0, чтобы их читал `#if` в C. В Kconfig программы параметр, которому нужна деталь, сравнивает
число: `depends on BOARD_TOUCH != 0`. Просто `depends on BOARD_TOUCH` читает число как «нет», и параметр не появляется
никогда (так проба рукописных часов потеряла прогноз).

Программа, у которой дисплей есть всегда, может подключать эти заголовки
безусловно и назвать `jef-sure/dgx` также и в собственном манифесте.
