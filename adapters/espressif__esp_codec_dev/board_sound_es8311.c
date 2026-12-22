/* Sound through an ES8311 or an ES8389: the codec is set up over I2C by esp_codec_dev and takes its samples over I2S. */
#include "board_sound_es8311.h"
#include "boards_esp_codec_dev.h"
#include "driver/i2s_std.h"
#include "soc/soc_caps.h"
#include "esp_codec_dev.h"
#include "esp_codec_dev_defaults.h"
#include "esp_log.h"

static const char *TAG = "board";

enum { SOUND_CHANNELS = 1, SOUND_BITS = 16 };

static i2s_chan_handle_t             sound_tx;
static bool                          sound_tx_enabled;
static const audio_codec_data_if_t  *sound_data;
static const audio_codec_ctrl_if_t  *sound_ctrl;
static const audio_codec_gpio_if_t  *sound_gpio;
static const audio_codec_if_t       *sound_codec;
static esp_codec_dev_handle_t        speaker;
static int                           speaker_index = -1;

enum { STEREO_FRAMES = 256 };

static esp_err_t codec_write(int16_t *samples, size_t count)
{
    return esp_codec_dev_write(speaker, samples, (int)(count * sizeof(*samples))) == ESP_CODEC_DEV_OK ? ESP_OK : ESP_FAIL;
}

/* A mono device of esp_codec_dev 1.6.2 sends the left slot only, and the speaker of an ES8389 may be on its right
 * output, as on the JC1060F570C: the device is opened in stereo and each sample goes in both channels. */
static esp_err_t codec_write_stereo(int16_t *samples, size_t count)
{
    static int16_t frames[STEREO_FRAMES * 2];
    for (size_t done = 0; done < count;) {
        size_t n = count - done < STEREO_FRAMES ? count - done : STEREO_FRAMES;
        for (size_t i = 0; i < n; ++i) frames[2 * i] = frames[2 * i + 1] = samples[done + i];
        if (esp_codec_dev_write(speaker, frames, (int)(n * 2 * sizeof(*frames))) != ESP_CODEC_DEV_OK) return ESP_FAIL;
        done += n;
    }
    return ESP_OK;
}

static const struct board_sound_output output        = {"esp_codec_dev_write", codec_write};
static const struct board_sound_output output_stereo = {"esp_codec_dev_write", codec_write_stereo};

/* Frees what init made before it failed; esp_codec_dev_delete closes the device. */
static void sound_release(void)
{
    if (speaker) esp_codec_dev_delete(speaker);
    if (sound_codec) audio_codec_delete_codec_if(sound_codec);
    if (sound_ctrl) audio_codec_delete_ctrl_if(sound_ctrl);
    if (sound_gpio) audio_codec_delete_gpio_if(sound_gpio);
    if (sound_data) audio_codec_delete_data_if(sound_data);
    if (sound_tx_enabled) i2s_channel_disable(sound_tx);
    if (sound_tx) i2s_del_channel(sound_tx);
    speaker          = NULL;
    sound_codec      = NULL;
    sound_ctrl       = NULL;
    sound_gpio       = NULL;
    sound_data       = NULL;
    sound_tx_enabled = false;
    sound_tx         = NULL;
}

/* The source of the I2S clock: a codec with no MCLK takes its clock from BCLK, and an ES8389 so clocked hisses and
 * clicks from the default source of an ESP32-S31 and plays clean from its APLL. 0 is the default. */
static int sound_clock(const struct board_sound_es8311 *codec)
{
#if SOC_I2S_SUPPORTS_APLL
    if (codec->no_mclk) return I2S_CLK_SRC_APLL;
#endif
    return 0;
}

/* The I2S channel the codec takes its samples on, enabled; false and nothing kept when it cannot be made. */
static bool sound_channel(const struct board_i2s_bus *bus, uint32_t rate, int clk_src)
{
    i2s_chan_config_t chan = I2S_CHANNEL_DEFAULT_CONFIG(bus->port, I2S_ROLE_MASTER);
    chan.dma_frame_num     = BOARD_SOUND_FRAMES;
    i2s_std_config_t std   = {
        .clk_cfg  = I2S_STD_CLK_DEFAULT_CONFIG(rate),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO),
        .gpio_cfg = {.mclk = (gpio_num_t)bus->mclk, .bclk = (gpio_num_t)bus->bclk, .ws = (gpio_num_t)bus->ws, .dout = (gpio_num_t)bus->dout, .din = (gpio_num_t)bus->din},
    };
    if (clk_src) std.clk_cfg.clk_src = (i2s_clock_src_t)clk_src;
    esp_err_t err = i2s_new_channel(&chan, &sound_tx, NULL);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "i2s_new_channel: %s", esp_err_to_name(err));
        sound_tx = NULL;
        return false;
    }
    /* enabled before esp_codec_dev_open: it disables the channel to set the format and logs an error if it was never enabled */
    err = i2s_channel_init_std_mode(sound_tx, &std);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "i2s_channel_init_std_mode: %s", esp_err_to_name(err));
        sound_release();
        return false;
    }
    err = i2s_channel_enable(sound_tx);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "i2s_channel_enable: %s", esp_err_to_name(err));
        sound_release();
        return false;
    }
    sound_tx_enabled = true;
    return true;
}

bool board_glue_sound_es8311_init(int index, const struct board_sound_entry *entry)
{
    if (speaker) return true;
    const struct board_sound_es8311 *codec = entry->es8311;
    i2c_master_bus_handle_t i2c = board_glue_i2c(codec->i2c_port);
    if (!i2c) {
        ESP_LOGE(TAG, "board_glue_i2c: no I2C bus on port %d for the codec", codec->i2c_port);
        return false;
    }
    const int clk_src = sound_clock(codec);
    if (!sound_channel(codec->i2s, entry->rate, clk_src)) return false;
    /* esp_codec_dev sets the clock of the channel again when it opens: the same source */
    sound_data = audio_codec_new_i2s_data(&(audio_codec_i2s_cfg_t){.port = codec->i2s->port, .tx_handle = sound_tx, .clk_src = clk_src});
    if (!sound_data) {
        ESP_LOGE(TAG, "audio_codec_new_i2s_data: NULL");
        sound_release();
        return false;
    }
    /* esp_codec_dev takes the 8-bit address */
    sound_ctrl = audio_codec_new_i2c_ctrl(&(audio_codec_i2c_cfg_t){.port = codec->i2c_port, .addr = codec->address << 1, .bus_handle = i2c});
    if (!sound_ctrl) {
        ESP_LOGE(TAG, "audio_codec_new_i2c_ctrl: NULL (I2C port %d, address 0x%02x)", codec->i2c_port, codec->address);
        sound_release();
        return false;
    }
    sound_gpio = audio_codec_new_gpio();
    if (!sound_gpio) {
        ESP_LOGE(TAG, "audio_codec_new_gpio: NULL");
        sound_release();
        return false;
    }
    const char *name = codec->chip == BOARD_CODEC_ES8389 ? "ES8389" : "ES8311";
    const esp_codec_dev_hw_gain_t gain = {.pa_voltage = codec->pa_voltage, .codec_dac_voltage = codec->codec_dac_voltage};
    if (codec->chip == BOARD_CODEC_ES8389) {
        /* no_dac_ref: the frame of the bus is two slots; with the reference of the DAC the codec counts four, and without
         * MCLK it then takes the bit clock for twice what the bus gives */
        es8389_codec_cfg_t es = {.ctrl_if = sound_ctrl, .gpio_if = sound_gpio, .codec_mode = ESP_CODEC_DEV_WORK_MODE_DAC, .pa_pin = codec->pa, .use_mclk = !codec->no_mclk,
                                 .hw_gain = gain, .no_dac_ref = true};
        sound_codec           = es8389_codec_new(&es);
    } else {
        es8311_codec_cfg_t es = {.ctrl_if = sound_ctrl, .gpio_if = sound_gpio, .codec_mode = ESP_CODEC_DEV_WORK_MODE_DAC, .pa_pin = codec->pa, .use_mclk = !codec->no_mclk, .hw_gain = gain};
        sound_codec           = es8311_codec_new(&es);
    }
    if (!sound_codec) {
        ESP_LOGE(TAG, "%s_codec_new: NULL, no %s at 0x%02x on I2C port %d", codec->chip == BOARD_CODEC_ES8389 ? "es8389" : "es8311", name, codec->address,
                 codec->i2c_port);
        sound_release();
        return false;
    }
    speaker = esp_codec_dev_new(&(esp_codec_dev_cfg_t){.dev_type = ESP_CODEC_DEV_TYPE_OUT, .codec_if = sound_codec, .data_if = sound_data});
    if (!speaker) {
        ESP_LOGE(TAG, "esp_codec_dev_new: NULL");
        sound_release();
        return false;
    }
    const bool                  stereo = codec->chip == BOARD_CODEC_ES8389;
    esp_codec_dev_sample_info_t format = {.sample_rate = entry->rate, .channel = stereo ? 2 : SOUND_CHANNELS, .bits_per_sample = SOUND_BITS};
    int                         ret    = esp_codec_dev_open(speaker, &format);
    if (ret != ESP_CODEC_DEV_OK) {
        ESP_LOGE(TAG, "esp_codec_dev_open: %d", ret);
        sound_release();
        return false;
    }
    ret = esp_codec_dev_set_out_vol(speaker, codec->volume);
    if (ret != ESP_CODEC_DEV_OK) ESP_LOGW(TAG, "esp_codec_dev_set_out_vol: %d, the volume stays the codec's own", ret);
    speaker_index = index;
    board_glue_sound_ready(index, stereo ? &output_stereo : &output);
    ESP_LOGI(TAG, "%s at %lu Hz", name, (unsigned long)entry->rate);
    return true;
}

esp_codec_dev_handle_t board_esp_codec_dev(const board_sound_t *sound)
{
    return sound && speaker && sound->index == speaker_index ? speaker : NULL;
}
