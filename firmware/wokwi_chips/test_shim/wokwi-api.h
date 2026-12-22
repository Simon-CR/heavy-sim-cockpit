#pragma once

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef int32_t pin_t;
typedef int32_t spi_dev_t;
typedef int32_t i2c_dev_t;

#define NO_PIN ((pin_t)-1)

enum {
  LOW = 0,
  HIGH = 1,
};

enum pin_mode_e {
  INPUT = 0,
  OUTPUT = 1,
  INPUT_PULLUP = 2,
  INPUT_PULLDOWN = 3,
  ANALOG = 4,
  OUTPUT_LOW = 16,
  OUTPUT_HIGH = 17,
};

enum pin_watch_edge_e {
  RISING = 1,
  FALLING = 2,
  BOTH = 3,
};

typedef struct {
  void *user_data;
  uint32_t edge;
  void (*pin_change)(void *user_data, pin_t pin, uint32_t value);
} pin_watch_config_t;

typedef struct {
  void *user_data;
  pin_t sck;
  pin_t mosi;
  pin_t miso;
  uint32_t mode;
  void (*done)(void *user_data, uint8_t *buffer, uint32_t count);
  uint32_t reserved[8];
} spi_config_t;

typedef struct {
  uint32_t address;
  pin_t scl;
  pin_t sda;
  bool (*connect)(void *user_data, uint32_t address, bool read);
  uint8_t (*read)(void *user_data);
  bool (*write)(void *user_data, uint8_t data);
  void (*disconnect)(void *user_data);
  void *user_data;
} i2c_config_t;

/* Core Wokwi Chips API functions used by mt6701.chip.c and pcf8574.chip.c */
pin_t pin_init(const char *name, uint32_t mode);
void pin_mode(pin_t pin, uint32_t mode);
uint32_t pin_read(pin_t pin);
void pin_write(pin_t pin, uint32_t value);
bool pin_watch(pin_t pin, const pin_watch_config_t *config);

uint32_t attr_init(const char *name, uint32_t default_value);
uint32_t attr_init_float(const char *name, float default_value);
uint32_t attr_read(uint32_t attr);
float attr_read_float(uint32_t attr);

spi_dev_t spi_init(const spi_config_t *config);
void spi_start(spi_dev_t spi, uint8_t *buffer, uint32_t count);
void spi_stop(spi_dev_t spi);

i2c_dev_t i2c_init(const i2c_config_t *config);

/* Host test harness control helpers */
void sim_reset(void);
void sim_set_attr_uint(const char *name, uint32_t val);
void sim_set_attr_float(const char *name, float val);
void sim_set_pin_by_name(const char *name, uint32_t value);
uint32_t sim_get_pin_mode_by_name(const char *name);
uint32_t sim_spi_transfer_frame24(spi_dev_t dev, pin_t cs_pin);
pin_t sim_find_pin(const char *name);
spi_dev_t sim_last_spi(void);
bool sim_i2c_probe(uint8_t addr);
bool sim_i2c_read_byte(uint8_t addr, uint8_t *out_byte);
bool sim_i2c_write_byte(uint8_t addr, uint8_t byte);

#ifdef __cplusplus
}
#endif
