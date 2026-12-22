#include "wokwi-api.h"

#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct {
  i2c_dev_t i2c;
  pin_t     p_pins[8];
  pin_t     int_pin;
  uint32_t  sw_attrs[8];
  uint8_t   port_latch;
} pcf8574_state_t;

static uint8_t pcf8574_sample_port(const pcf8574_state_t *chip) {
  uint8_t value = 0xFFU;
  for (uint8_t i = 0U; i < 8U; ++i) {
    bool slider_pressed = (attr_read(chip->sw_attrs[i]) != 0U);
    bool ext_low        = (pin_read(chip->p_pins[i]) == LOW);
    bool latch_low      = ((chip->port_latch & (uint8_t)(1U << i)) == 0U);
    if (slider_pressed || ext_low || latch_low) {
      value &= (uint8_t)~(1U << i);
    }
  }
  return value;
}

static bool on_i2c_connect(void *user_data, uint32_t address, bool read) {
  (void)user_data;
  (void)address;
  (void)read;
  return true; /* ACK matching I2C address */
}

static uint8_t on_i2c_read(void *user_data) {
  pcf8574_state_t *chip = (pcf8574_state_t *)user_data;
  pin_write(chip->int_pin, HIGH);
  return pcf8574_sample_port(chip);
}

static bool on_i2c_write(void *user_data, uint8_t data) {
  pcf8574_state_t *chip = (pcf8574_state_t *)user_data;
  chip->port_latch = data;
  for (uint8_t i = 0U; i < 8U; ++i) {
    if ((data & (uint8_t)(1U << i)) == 0U) {
      pin_mode(chip->p_pins[i], OUTPUT_LOW);
    } else {
      pin_mode(chip->p_pins[i], INPUT_PULLUP);
    }
  }
  return true;
}

static void on_i2c_disconnect(void *user_data) {
  (void)user_data;
}

void chip_init(void) {
  static const char *kPortNames[8] = {"P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7"};
  static const char *kSwNames[8]   = {"sw0", "sw1", "sw2", "sw3", "sw4", "sw5", "sw6", "sw7"};

  pcf8574_state_t *chip = (pcf8574_state_t *)calloc(1, sizeof(pcf8574_state_t));
  if (!chip) {
    return;
  }

  chip->port_latch = 0xFFU; /* PCF8574T power-on default: all quasi-bidirectional ports HIGH */
  pin_init("VCC", INPUT);
  pin_init("GND", INPUT);
  chip->int_pin = pin_init("INT", OUTPUT_HIGH);

  for (uint8_t i = 0U; i < 8U; ++i) {
    chip->p_pins[i]   = pin_init(kPortNames[i], INPUT_PULLUP);
    chip->sw_attrs[i] = attr_init(kSwNames[i], 0U);
  }

  uint32_t addr_attr = attr_init("address", 0x20U);
  uint32_t i2c_addr  = attr_read(addr_attr) & 0x7FU;
  if (i2c_addr == 0U) {
    i2c_addr = 0x20U;
  }

  const i2c_config_t i2c_cfg = {
    .address    = i2c_addr,
    .scl        = pin_init("SCL", INPUT_PULLUP),
    .sda        = pin_init("SDA", INPUT_PULLUP),
    .connect    = on_i2c_connect,
    .read       = on_i2c_read,
    .write      = on_i2c_write,
    .disconnect = on_i2c_disconnect,
    .user_data  = chip,
  };
  chip->i2c = i2c_init(&i2c_cfg);
}
