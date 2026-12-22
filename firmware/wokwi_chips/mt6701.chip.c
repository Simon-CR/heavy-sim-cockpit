#include "wokwi-api.h"

#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
  spi_dev_t spi;
  pin_t     cs_pin;
  pin_t     miso_pin;
  uint32_t  angle_attr;
  uint32_t  mag_status_attr;
  uint8_t   tx_buf[3];
} mt6701_state_t;

static uint8_t mt6701_chip_crc6(uint32_t data18) {
  /* MT6701 6-bit CRC: polynomial x^6 + x + 1 (0x43), MSB first over 18 bits */
  uint8_t crc = 0U;
  for (int i = 17; i >= 0; --i) {
    uint8_t bit = (uint8_t)((data18 >> i) & 0x01U);
    uint8_t inv = (uint8_t)(bit ^ ((crc >> 5) & 0x01U));
    crc = (uint8_t)((crc << 1) & 0x3FU);
    if (inv) {
      crc ^= 0x03U;
    }
  }
  return crc;
}

static uint16_t mt6701_deg_to_angle14(float deg) {
  while (deg >= 360.0f) {
    deg -= 360.0f;
  }
  while (deg < 0.0f) {
    deg += 360.0f;
  }
  int32_t counts = (int32_t)((deg * (16384.0f / 360.0f)) + 0.5f);
  return (uint16_t)((uint32_t)counts & 0x3FFFU);
}

static uint8_t mt6701_map_mag_status(uint32_t mag_status_ctrl) {
  if (mag_status_ctrl == 0U) {
    return 0x00U; /* Optimal field */
  }
  if (mag_status_ctrl == 1U) {
    return 0x01U; /* Field weak (Mg0) */
  }
  if (mag_status_ctrl == 2U) {
    return 0x02U; /* Field too strong (Mg1) */
  }
  return (uint8_t)(mag_status_ctrl & 0x0FU);
}

static uint32_t mt6701_chip_build_frame(uint16_t angle14, uint8_t status4) {
  uint32_t data18 = (((uint32_t)(angle14 & 0x3FFFU)) << 4) | (uint32_t)(status4 & 0x0FU);
  uint8_t  crc6   = mt6701_chip_crc6(data18);
  return (data18 << 6) | (uint32_t)(crc6 & 0x3FU);
}

static void mt6701_prepare_frame(mt6701_state_t *chip) {
  float    deg     = attr_read_float(chip->angle_attr);
  uint32_t mag_raw = attr_read(chip->mag_status_attr);
  uint16_t angle14 = mt6701_deg_to_angle14(deg);
  uint8_t  status4 = mt6701_map_mag_status(mag_raw);
  uint32_t frame24 = mt6701_chip_build_frame(angle14, status4);

  chip->tx_buf[0] = (uint8_t)((frame24 >> 16) & 0xFFU);
  chip->tx_buf[1] = (uint8_t)((frame24 >> 8) & 0xFFU);
  chip->tx_buf[2] = (uint8_t)(frame24 & 0xFFU);
}

static void on_spi_done(void *user_data, uint8_t *buffer, uint32_t count) {
  mt6701_state_t *chip = (mt6701_state_t *)user_data;
  (void)buffer;
  (void)count;
  if (pin_read(chip->cs_pin) == LOW) {
    memset(chip->tx_buf, 0, sizeof(chip->tx_buf));
    spi_start(chip->spi, chip->tx_buf, sizeof(chip->tx_buf));
  }
}

static void on_cs_change(void *user_data, pin_t pin, uint32_t value) {
  mt6701_state_t *chip = (mt6701_state_t *)user_data;
  (void)pin;
  if (value == LOW) {
    mt6701_prepare_frame(chip);
    pin_mode(chip->miso_pin, OUTPUT);
    spi_start(chip->spi, chip->tx_buf, sizeof(chip->tx_buf));
  } else {
    spi_stop(chip->spi);
    pin_mode(chip->miso_pin, INPUT);
  }
}

void chip_init(void) {
  mt6701_state_t *chip = (mt6701_state_t *)calloc(1, sizeof(mt6701_state_t));
  if (!chip) {
    return;
  }

  pin_init("VCC", INPUT);
  pin_init("GND", INPUT);
  chip->cs_pin   = pin_init("CS", INPUT_PULLUP);
  chip->miso_pin = pin_init("MISO", INPUT);

  chip->angle_attr      = attr_init_float("angleDeg", 180.0f);
  chip->mag_status_attr = attr_init("magStatus", 0U);

  const spi_config_t spi_cfg = {
    .user_data = chip,
    .sck       = pin_init("SCK", INPUT),
    .mosi      = NO_PIN,
    .miso      = chip->miso_pin,
    .mode      = 1U, /* MT6701CT-STD SSI/SPI operates in SPI_MODE1 (CPOL=0, CPHA=1) */
    .done      = on_spi_done,
  };
  chip->spi = spi_init(&spi_cfg);

  const pin_watch_config_t cs_watch = {
    .user_data  = chip,
    .edge       = BOTH,
    .pin_change = on_cs_change,
  };
  pin_watch(chip->cs_pin, &cs_watch);
}
