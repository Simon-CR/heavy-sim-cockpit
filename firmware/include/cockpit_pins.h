#pragma once

#include <stdint.h>

// Hardware pinout strictly matching docs/SPEC_CONTRACT.md Section 3.2.
// Never assign switches or encoders to ESP32-S3 strapping pins (e.g. GPIO45).

namespace CockpitPins {

// Shared SPI2 bus for MT6701 14-bit magnetic encoders
static constexpr int8_t MT_SCK  = 12;
static constexpr int8_t MT_MISO = 13;

// MT6701 Chip Selects (Left & Right Sticks)
static constexpr int8_t CS_X  = 10;  // Gimbal X
static constexpr int8_t CS_Y  = 9;   // Gimbal Y
static constexpr int8_t CS_R1 = 8;   // Grip Thumb Roller 1
static constexpr int8_t CS_R2 = 7;   // Grip Thumb Roller 2

// I2C Bus (PCF8574T expanders: 0x20 primary, 0x21 optional console bank 2)
static constexpr int8_t  I2C_SDA = 17;
static constexpr int8_t  I2C_SCL = 18;
static constexpr uint8_t PCF_ADDR_PRIMARY   = 0x20;
static constexpr uint8_t PCF_ADDR_SECONDARY = 0x21;

// Battery voltage divider (100k / 100k after physical SW_PWR slide switch)
static constexpr int8_t BATT_ADC = 1;  // ADC1_CH0

// Side Console analog levers (B10K linear/rotary pots)
static constexpr int8_t CONSOLE_POT1 = 2;  // Hand Throttle
static constexpr int8_t CONSOLE_POT2 = 5;  // Aux Lever 1 (GPIO5 / ADC1_CH4, off GPIO3 strapping pin)
static constexpr int8_t CONSOLE_POT3 = 4;  // Aux Lever 2

// Side Console EC11 Quadrature Encoders w/ push
static constexpr int8_t ENC1_A  = 38;
static constexpr int8_t ENC1_B  = 39;
static constexpr int8_t ENC1_SW = 40;

static constexpr int8_t ENC2_A  = 41;
static constexpr int8_t ENC2_B  = 42;
static constexpr int8_t ENC2_SW = 16;  // Moved off GPIO45 strapping pin

// Config / OTA tactile button (active-low, 10k external + internal pull-up)
static constexpr int8_t CONFIG_BTN = 21;

// Status WS2812B RGB LED (main_controller; dongle uses GPIO21/RGB if available)
static constexpr int8_t STATUS_LED = 48;

// Dongle pairing button (XIAO / S3-Zero BOOT button is GPIO0, or GPIO21)
static constexpr int8_t DONGLE_PAIR_BTN = 0;

}  // namespace CockpitPins
