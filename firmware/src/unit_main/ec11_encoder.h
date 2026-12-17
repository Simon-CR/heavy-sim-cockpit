#pragma once

#include <stdint.h>

// Quadrature EC11 rotary encoder + active-low push switch.
// Converts detents into clean 35 ms momentary HID button pulses (CW, CCW, Push).
class Ec11Encoder {
public:
    static constexpr uint32_t DEFAULT_PULSE_MS = 35;

    Ec11Encoder() = default;
    void begin(int8_t pin_a, int8_t pin_b, int8_t pin_sw);

    // Samples pins and returns 3-bit mask: bit0 = CW pulse, bit1 = CCW pulse, bit2 = Push held.
    uint8_t update(uint32_t now_ms);

private:
    int8_t   pin_a_  = -1;
    int8_t   pin_b_  = -1;
    int8_t   pin_sw_ = -1;
    uint8_t  prev_ab_ = 0;
    int8_t   accum_   = 0;
    uint32_t cw_until_ms_  = 0;
    uint32_t ccw_until_ms_ = 0;
};
