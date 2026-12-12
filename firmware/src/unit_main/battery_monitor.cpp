#include "battery_monitor.h"

#include <Arduino.h>
#include "input_logic.h"

void BatteryMonitor::begin(int8_t adc_pin) {
    adc_pin_ = adc_pin;
    if (adc_pin_ >= 0) {
        analogReadResolution(12);
        analogSetPinAttenuation((uint8_t)adc_pin_, ADC_11db);
        const uint32_t mv = analogReadMilliVolts((uint8_t)adc_pin_) * 2U;  // 100k/100k divider
        filtered_mv_ = (uint16_t)mv;
        pct_ = battery_mv_to_pct(filtered_mv_);
    }
}

void BatteryMonitor::update(uint32_t now_ms) {
    if (adc_pin_ < 0 || (now_ms - last_read_ms_ < 500U)) {
        return;
    }
    last_read_ms_ = now_ms;

    // 100k / 100k voltage divider -> multiply ADC pin mV by 2
    const uint32_t sample_mv = analogReadMilliVolts((uint8_t)adc_pin_) * 2U;
    if (filtered_mv_ == 0) {
        filtered_mv_ = (uint16_t)sample_mv;
    } else {
        // Gentle EMA smoothing (7/8 old + 1/8 new)
        filtered_mv_ = (uint16_t)((filtered_mv_ * 7U + sample_mv) / 8U);
    }
    pct_ = battery_mv_to_pct(filtered_mv_);
}
