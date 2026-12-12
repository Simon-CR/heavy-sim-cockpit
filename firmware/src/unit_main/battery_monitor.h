#pragma once

#include <stdint.h>

class BatteryMonitor {
public:
    BatteryMonitor() = default;
    void begin(int8_t adc_pin);
    void update(uint32_t now_ms);

    uint16_t voltage_mv() const { return filtered_mv_; }
    uint8_t  percent() const { return pct_; }

private:
    int8_t   adc_pin_     = -1;
    uint16_t filtered_mv_ = 0;
    uint8_t  pct_         = 100;
    uint32_t last_read_ms_ = 0;
};
