#include "wokwi-api.h"
#include "input_logic.h"

#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern "C" {
void mt6701_chip_init(void);
void pcf8574_chip_init(void);
}

/* -------------------------------------------------------------------------
 * Minimal deterministic Wokwi Chip API host simulator
 * ------------------------------------------------------------------------- */
namespace {

struct SimPin {
  char name[32];
  uint32_t mode;
  uint32_t value;
  bool watched;
  pin_watch_config_t watch_cfg;
};

struct SimAttr {
  char name[32];
  bool is_float;
  uint32_t u_val;
  float f_val;
};

struct SimSpi {
  spi_config_t cfg;
  uint8_t *active_buf;
  uint32_t active_len;
  bool running;
};

struct SimI2c {
  i2c_config_t cfg;
  bool active;
};

constexpr int kMaxPins = 64;
constexpr int kMaxAttrs = 64;
constexpr int kMaxSpis = 8;
constexpr int kMaxI2cs = 8;

SimPin g_pins[kMaxPins];
int g_num_pins = 0;

SimAttr g_attrs[kMaxAttrs];
int g_num_attrs = 0;

SimSpi g_spis[kMaxSpis];
int g_num_spis = 0;

SimI2c g_i2cs[kMaxI2cs];
int g_num_i2cs = 0;

int find_or_create_attr(const char *name) {
  for (int i = 0; i < g_num_attrs; ++i) {
    if (strcmp(g_attrs[i].name, name) == 0) {
      return i;
    }
  }
  assert(g_num_attrs < kMaxAttrs);
  int idx = g_num_attrs++;
  memset(&g_attrs[idx], 0, sizeof(SimAttr));
  snprintf(g_attrs[idx].name, sizeof(g_attrs[idx].name), "%s", name);
  return idx;
}

}  // namespace

extern "C" {

void sim_reset(void) {
  memset(g_pins, 0, sizeof(g_pins));
  g_num_pins = 0;
  memset(g_attrs, 0, sizeof(g_attrs));
  g_num_attrs = 0;
  memset(g_spis, 0, sizeof(g_spis));
  g_num_spis = 0;
  memset(g_i2cs, 0, sizeof(g_i2cs));
  g_num_i2cs = 0;
}

pin_t pin_init(const char *name, uint32_t mode) {
  assert(g_num_pins < kMaxPins);
  int idx = g_num_pins++;
  memset(&g_pins[idx], 0, sizeof(SimPin));
  snprintf(g_pins[idx].name, sizeof(g_pins[idx].name), "%s", name);
  g_pins[idx].mode = mode;
  g_pins[idx].value = (mode == INPUT_PULLUP || mode == OUTPUT_HIGH) ? HIGH : LOW;
  return idx;
}

void pin_mode(pin_t pin, uint32_t mode) {
  assert(pin >= 0 && pin < g_num_pins);
  g_pins[pin].mode = mode;
  if (mode == OUTPUT_LOW) {
    g_pins[pin].value = LOW;
  } else if (mode == OUTPUT_HIGH || mode == INPUT_PULLUP) {
    g_pins[pin].value = HIGH;
  }
}

uint32_t pin_read(pin_t pin) {
  assert(pin >= 0 && pin < g_num_pins);
  return g_pins[pin].value;
}

void pin_write(pin_t pin, uint32_t value) {
  assert(pin >= 0 && pin < g_num_pins);
  uint32_t prev = g_pins[pin].value;
  g_pins[pin].value = value ? HIGH : LOW;
  if (g_pins[pin].watched && prev != g_pins[pin].value) {
    uint32_t edge = g_pins[pin].value ? RISING : FALLING;
    if ((g_pins[pin].watch_cfg.edge & edge) != 0U && g_pins[pin].watch_cfg.pin_change) {
      g_pins[pin].watch_cfg.pin_change(g_pins[pin].watch_cfg.user_data, pin, g_pins[pin].value);
    }
  }
}

bool pin_watch(pin_t pin, const pin_watch_config_t *config) {
  assert(pin >= 0 && pin < g_num_pins);
  assert(config != nullptr);
  g_pins[pin].watched = true;
  g_pins[pin].watch_cfg = *config;
  return true;
}

uint32_t attr_init(const char *name, uint32_t default_value) {
  /* Preserve pre-seeded test attribute if already set before chip_init */
  for (int i = 0; i < g_num_attrs; ++i) {
    if (strcmp(g_attrs[i].name, name) == 0) {
      return (uint32_t)i;
    }
  }
  int idx = find_or_create_attr(name);
  g_attrs[idx].is_float = false;
  g_attrs[idx].u_val = default_value;
  return (uint32_t)idx;
}

uint32_t attr_init_float(const char *name, float default_value) {
  for (int i = 0; i < g_num_attrs; ++i) {
    if (strcmp(g_attrs[i].name, name) == 0) {
      return (uint32_t)i;
    }
  }
  int idx = find_or_create_attr(name);
  g_attrs[idx].is_float = true;
  g_attrs[idx].f_val = default_value;
  return (uint32_t)idx;
}

uint32_t attr_read(uint32_t attr) {
  assert((int)attr >= 0 && (int)attr < g_num_attrs);
  return g_attrs[attr].u_val;
}

float attr_read_float(uint32_t attr) {
  assert((int)attr >= 0 && (int)attr < g_num_attrs);
  return g_attrs[attr].f_val;
}

spi_dev_t spi_init(const spi_config_t *config) {
  assert(g_num_spis < kMaxSpis);
  assert(config != nullptr);
  int idx = g_num_spis++;
  g_spis[idx].cfg = *config;
  g_spis[idx].active_buf = nullptr;
  g_spis[idx].active_len = 0;
  g_spis[idx].running = false;
  return idx;
}

void spi_start(spi_dev_t spi, uint8_t *buffer, uint32_t count) {
  assert(spi >= 0 && spi < g_num_spis);
  g_spis[spi].active_buf = buffer;
  g_spis[spi].active_len = count;
  g_spis[spi].running = true;
}

void spi_stop(spi_dev_t spi) {
  assert(spi >= 0 && spi < g_num_spis);
  g_spis[spi].running = false;
}

i2c_dev_t i2c_init(const i2c_config_t *config) {
  assert(g_num_i2cs < kMaxI2cs);
  assert(config != nullptr);
  int idx = g_num_i2cs++;
  g_i2cs[idx].cfg = *config;
  g_i2cs[idx].active = true;
  return idx;
}

void sim_set_attr_uint(const char *name, uint32_t val) {
  int idx = find_or_create_attr(name);
  g_attrs[idx].is_float = false;
  g_attrs[idx].u_val = val;
}

void sim_set_attr_float(const char *name, float val) {
  int idx = find_or_create_attr(name);
  g_attrs[idx].is_float = true;
  g_attrs[idx].f_val = val;
}

void sim_set_pin_by_name(const char *name, uint32_t value) {
  pin_t p = sim_find_pin(name);
  assert(p >= 0);
  pin_write(p, value);
}

uint32_t sim_get_pin_mode_by_name(const char *name) {
  pin_t p = sim_find_pin(name);
  assert(p >= 0);
  return g_pins[p].mode;
}

pin_t sim_find_pin(const char *name) {
  for (int i = g_num_pins - 1; i >= 0; --i) {
    if (strcmp(g_pins[i].name, name) == 0) {
      return i;
    }
  }
  return -1;
}

spi_dev_t sim_last_spi(void) {
  return g_num_spis - 1;
}

uint32_t sim_spi_transfer_frame24(spi_dev_t dev, pin_t cs_pin) {
  assert(dev >= 0 && dev < g_num_spis);
  /* Assert CS LOW -> clock 3 bytes -> deassert CS HIGH */
  pin_write(cs_pin, LOW);
  assert(g_spis[dev].running);
  assert(g_spis[dev].active_buf != nullptr);
  assert(g_spis[dev].active_len >= 3U);
  assert(g_pins[g_spis[dev].cfg.miso].mode == OUTPUT);

  uint8_t b0 = g_spis[dev].active_buf[0];
  uint8_t b1 = g_spis[dev].active_buf[1];
  uint8_t b2 = g_spis[dev].active_buf[2];
  if (g_spis[dev].cfg.done) {
    g_spis[dev].cfg.done(g_spis[dev].cfg.user_data, g_spis[dev].active_buf, 3U);
  }
  pin_write(cs_pin, HIGH);
  assert(!g_spis[dev].running);
  assert(g_pins[g_spis[dev].cfg.miso].mode == INPUT);

  return ((uint32_t)b0 << 16) | ((uint32_t)b1 << 8) | (uint32_t)b2;
}

static SimI2c *find_i2c_dev(uint8_t addr) {
  for (int i = 0; i < g_num_i2cs; ++i) {
    if (g_i2cs[i].active && g_i2cs[i].cfg.address == addr) {
      return &g_i2cs[i];
    }
  }
  return nullptr;
}

bool sim_i2c_probe(uint8_t addr) {
  SimI2c *dev = find_i2c_dev(addr);
  if (!dev || !dev->cfg.connect) {
    return false;
  }
  bool ack = dev->cfg.connect(dev->cfg.user_data, addr, false);
  if (dev->cfg.disconnect) {
    dev->cfg.disconnect(dev->cfg.user_data);
  }
  return ack;
}

bool sim_i2c_read_byte(uint8_t addr, uint8_t *out_byte) {
  SimI2c *dev = find_i2c_dev(addr);
  if (!dev || !dev->cfg.connect || !dev->cfg.read) {
    return false;
  }
  if (!dev->cfg.connect(dev->cfg.user_data, addr, true)) {
    return false;
  }
  *out_byte = dev->cfg.read(dev->cfg.user_data);
  if (dev->cfg.disconnect) {
    dev->cfg.disconnect(dev->cfg.user_data);
  }
  return true;
}

bool sim_i2c_write_byte(uint8_t addr, uint8_t byte) {
  SimI2c *dev = find_i2c_dev(addr);
  if (!dev || !dev->cfg.connect || !dev->cfg.write) {
    return false;
  }
  if (!dev->cfg.connect(dev->cfg.user_data, addr, false)) {
    return false;
  }
  bool ack = dev->cfg.write(dev->cfg.user_data, byte);
  if (dev->cfg.disconnect) {
    dev->cfg.disconnect(dev->cfg.user_data);
  }
  return ack;
}

}  // extern "C"

int main(void) {
  /* -----------------------------------------------------------------------
   * 1. MT6701 Edge Angles & Magnetic Status Fault Parity vs cockpit_core
   * ----------------------------------------------------------------------- */
  sim_reset();
  mt6701_chip_init();
  const spi_dev_t spi0 = sim_last_spi();
  const pin_t cs0 = sim_find_pin("CS");
  assert(g_spis[spi0].cfg.mode == 1U);

  struct EdgeCase {
    float deg;
    uint16_t expected_angle14;
    uint32_t mag_ctrl;
    uint8_t expected_status4;
    bool expected_warn;
    uint8_t expected_health;
  };
  const EdgeCase edges[] = {
    {0.0f,   0U,     0U, 0x00U, false, 100U},
    {90.0f,  4096U,  0U, 0x00U, false, 100U},
    {180.0f, 8192U,  0U, 0x00U, false, 100U},
    {270.0f, 12288U, 0U, 0x00U, false, 100U},
    {359.9f, 16379U, 0U, 0x00U, false, 100U},
    {360.0f, 0U,     0U, 0x00U, false, 100U},
    {90.0f,  4096U,  1U, 0x01U, true,  35U},
    {180.0f, 8192U,  2U, 0x02U, true,  55U},
    {270.0f, 12288U, 1U, 0x01U, true,  35U},
    {359.9f, 16379U, 2U, 0x02U, true,  55U},
  };

  for (size_t i = 0; i < sizeof(edges) / sizeof(edges[0]); ++i) {
    const EdgeCase &tc = edges[i];
    sim_set_attr_float("angleDeg", tc.deg);
    sim_set_attr_uint("magStatus", tc.mag_ctrl);

    const uint32_t chip_frame = sim_spi_transfer_frame24(spi0, cs0);
    const uint32_t core_frame = mt6701_encode_frame(tc.expected_angle14, tc.expected_status4);
    if (chip_frame != core_frame) {
      fprintf(stderr,
              "FAIL edge[%zu] deg=%.1f status=%u: chip=0x%06X core=0x%06X\n",
              i, tc.deg, tc.mag_ctrl, chip_frame, core_frame);
      return 1;
    }

    const Mt6701Decoded_t dec = mt6701_decode_frame(chip_frame);
    const Mt6701Decoded_t core_dec = mt6701_decode_frame(core_frame);
    assert(dec.ok == core_dec.ok);
    assert(dec.angle14 == core_dec.angle14);
    assert(dec.mag_status == core_dec.mag_status);
    assert(dec.mag_warn == core_dec.mag_warn);
    assert(dec.field_health_pct == core_dec.field_health_pct);
    assert(dec.ok);
    assert(dec.angle14 == tc.expected_angle14);
    assert(dec.mag_status == tc.expected_status4);
    assert(dec.mag_warn == tc.expected_warn);
    assert(dec.field_health_pct == tc.expected_health);
    printf("EDGE PASS: angle=%5.1f deg -> angle14=%5u magStatus=%u frame=0x%06X health=%3u%% (%s)\n",
           tc.deg, dec.angle14, dec.mag_status, chip_frame, dec.field_health_pct, dec.status_text);
  }

  /* -----------------------------------------------------------------------
   * 2. Exhaustive 14-bit Sweep (all 16,384 angles x 3 magStatus = 49,152 frames)
   * ----------------------------------------------------------------------- */
  uint32_t sweep_count = 0U;
  for (uint32_t mag = 0U; mag <= 2U; ++mag) {
    sim_set_attr_uint("magStatus", mag);
    for (uint32_t a14 = 0U; a14 < 16384U; ++a14) {
      const float deg = ((float)a14 * 360.0f) / 16384.0f;
      sim_set_attr_float("angleDeg", deg);
      const uint32_t chip_frame = sim_spi_transfer_frame24(spi0, cs0);
      const uint32_t core_frame = mt6701_encode_frame((uint16_t)a14, (uint8_t)mag);
      assert(chip_frame == core_frame);
      const Mt6701Decoded_t dec = mt6701_decode_frame(chip_frame);
      assert(dec.ok);
      assert(dec.angle14 == (uint16_t)a14);
      assert(dec.mag_status == (uint8_t)mag);
      sweep_count++;
    }
  }
  printf("SWEEP PASS: %u / %u frames bit-exact against cockpit_core::mt6701_encode_frame\n",
         sweep_count, sweep_count);

  /* -----------------------------------------------------------------------
   * 3. PCF8574T I2C 0x20 Active-Low Parity Test (all 8 channels SW0..SW7)
   * ----------------------------------------------------------------------- */
  sim_reset();
  pcf8574_chip_init();
  assert(sim_i2c_probe(0x20U));
  assert(!sim_i2c_probe(0x21U));

  uint8_t raw = 0U;
  assert(sim_i2c_read_byte(0x20U, &raw));
  assert(raw == 0xFFU);
  assert((uint8_t)(~raw) == 0x00U);

  const char *sw_names[8] = {"sw0", "sw1", "sw2", "sw3", "sw4", "sw5", "sw6", "sw7"};
  for (int bit = 0; bit < 8; ++bit) {
    for (int j = 0; j < 8; ++j) {
      sim_set_attr_uint(sw_names[j], (j == bit) ? 1U : 0U);
    }
    assert(sim_i2c_read_byte(0x20U, &raw));
    const uint8_t active_low = (uint8_t)(~raw);
    assert(active_low == (uint8_t)(1U << bit));
  }

  /* Verify Pinky Shift + Trigger combo (SW3 + SW4 = 0x18) */
  for (int j = 0; j < 8; ++j) {
    sim_set_attr_uint(sw_names[j], (j == 3 || j == 4) ? 1U : 0U);
  }
  assert(sim_i2c_read_byte(0x20U, &raw));
  assert((uint8_t)(~raw) == 0x18U);
  assert(apply_pinky_shift((uint8_t)(~raw), 4, 4) == 0x80UL);

  /* Verify external physical button on P1 pulling LOW works alongside sliders */
  for (int j = 0; j < 8; ++j) {
    sim_set_attr_uint(sw_names[j], 0U);
  }
  sim_set_pin_by_name("P1", LOW);
  assert(sim_i2c_read_byte(0x20U, &raw));
  assert((uint8_t)(~raw) == 0x02U);
  assert(detect_boot_web_trigger(UNIT_ID_CONSOLE, false, true, (uint8_t)(~raw)) == BOOT_WEB_CONSOLE_START_HOLD);

  printf("PCF8574 PASS: 0x20 probe, SW0..SW7 active-low bitmask, pinky-shift & P1 external pin verified.\n");
  return 0;
}
