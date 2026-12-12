#include "status_led.h"

#include <Arduino.h>

StatusLed::StatusLed(int8_t pin, bool is_ws2812)
    : pin_(pin),
      is_ws2812_(is_ws2812),
      pattern_(LED_OFF),
      last_update_ms_(0),
      last_r_(255),
      last_g_(255),
      last_b_(255) {}

void StatusLed::begin() {
    if (pin_ < 0) return;
    if (!is_ws2812_) {
        pinMode(pin_, OUTPUT);
        digitalWrite(pin_, HIGH);  // active-low user LED off
    } else {
        write_rgb(0, 0, 0);
    }
}

void StatusLed::set_pattern(LedPattern_t pattern) {
    pattern_ = pattern;
}

void StatusLed::write_rgb(uint8_t r, uint8_t g, uint8_t b) {
    if (pin_ < 0) return;
    if (r == last_r_ && g == last_g_ && b == last_b_) {
        return;
    }
    last_r_ = r;
    last_g_ = g;
    last_b_ = b;
    if (is_ws2812_) {
        neopixelWrite((uint8_t)pin_, r, g, b);
    } else {
        // Active-low monochrome fallback LED
        digitalWrite(pin_, (r > 0 || g > 0 || b > 0) ? LOW : HIGH);
    }
}

void StatusLed::update(uint32_t now_ms) {
    if (pin_ < 0) return;
    if (now_ms - last_update_ms_ < 40U) {
        return;
    }
    last_update_ms_ = now_ms;

    uint8_t r = 0, g = 0, b = 0;
    const uint32_t phase = now_ms % 1000U;
    const bool blink_fast = (now_ms % 250U) < 125U;
    const bool blink_slow = phase < 500U;

    switch (pattern_) {
        case LED_CONNECTED:
            // Soft sage green
            r = 14; g = 34; b = 12;
            break;
        case LED_USB_WIRED:
            // Warm linen white
            r = 28; g = 24; b = 18;
            break;
        case LED_BLE_MODE:
            // Soft muted slate-sage pulse
            if (blink_slow) { r = 12; g = 26; b = 30; }
            break;
        case LED_PROFILE_FLASH:
            // Crisp Terracotta-Sand flash when vehicle mode syncs
            if ((now_ms % 120U) < 60U) { r = 64; g = 38; b = 16; }
            break;
        case LED_PAIRING:
            // Terracotta fast pulse
            if (blink_fast) { r = 52; g = 22; b = 12; }
            break;
        case LED_CONFIG_AP:
            // Warm sand/amber slow pulse
            if (blink_slow) { r = 48; g = 34; b = 14; }
            else            { r = 16; g = 11; b = 4; }
            break;
        case LED_WARN_MAG:
            // Terracotta-red warning flash
            if (blink_fast) { r = 64; g = 10; b = 8; }
            break;
        case LED_SEARCHING:
            // Dim warm amber
            if (blink_slow) { r = 24; g = 16; b = 6; }
            break;
        case LED_OFF:
        default:
            break;
    }
    write_rgb(r, g, b);
}
