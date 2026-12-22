#pragma once

#include <stdint.h>

enum LedPattern_t : uint8_t {
    LED_OFF = 0,
    LED_SEARCHING,
    LED_CONNECTED,
    LED_PAIRING,
    LED_CONFIG_AP,
    LED_WARN_MAG,
    LED_USB_WIRED,
    LED_BLE_MODE,
    LED_PROFILE_FLASH
};

class StatusLed {
public:
    explicit StatusLed(int8_t pin, bool is_ws2812 = true);
    void begin();
    void set_pattern(LedPattern_t pattern);
    void update(uint32_t now_ms);

private:
    int8_t       pin_;
    bool         is_ws2812_;
    LedPattern_t pattern_;
    uint32_t     last_update_ms_;
    uint8_t      last_r_, last_g_, last_b_;

    void write_rgb(uint8_t r, uint8_t g, uint8_t b);
};
