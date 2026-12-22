#include "ec11_encoder.h"

#include <Arduino.h>

void Ec11Encoder::begin(int8_t pin_a, int8_t pin_b, int8_t pin_sw) {
    pin_a_  = pin_a;
    pin_b_  = pin_b;
    pin_sw_ = pin_sw;

    if (pin_a_ >= 0)  pinMode(pin_a_, INPUT_PULLUP);
    if (pin_b_ >= 0)  pinMode(pin_b_, INPUT_PULLUP);
    if (pin_sw_ >= 0) pinMode(pin_sw_, INPUT_PULLUP);

    uint8_t a = (pin_a_ >= 0) ? (uint8_t)digitalRead(pin_a_) : 1U;
    uint8_t b = (pin_b_ >= 0) ? (uint8_t)digitalRead(pin_b_) : 1U;
    prev_ab_ = (uint8_t)((a << 1) | b);
    accum_   = 0;
}

uint8_t Ec11Encoder::update(uint32_t now_ms) {
    // Full-step Gray-code quadrature transition table
    static const int8_t kTable[16] = {
         0, -1,  1,  0,
         1,  0,  0, -1,
        -1,  0,  0,  1,
         0,  1, -1,  0
    };

    if (pin_a_ >= 0 && pin_b_ >= 0) {
        const uint8_t a = (uint8_t)digitalRead(pin_a_);
        const uint8_t b = (uint8_t)digitalRead(pin_b_);
        const uint8_t curr_ab = (uint8_t)((a << 1) | b);
        if (curr_ab != prev_ab_) {
            const uint8_t idx = (uint8_t)((prev_ab_ << 2) | curr_ab);
            accum_ += kTable[idx];
            prev_ab_ = curr_ab;

            if (accum_ >= 4) {
                accum_ = 0;
                cw_until_ms_ = now_ms + DEFAULT_PULSE_MS;
            } else if (accum_ <= -4) {
                accum_ = 0;
                ccw_until_ms_ = now_ms + DEFAULT_PULSE_MS;
            }
        }
    }

    uint8_t out = 0;
    if ((int32_t)(cw_until_ms_ - now_ms) > 0) {
        out |= (1U << 0);
    }
    if ((int32_t)(ccw_until_ms_ - now_ms) > 0) {
        out |= (1U << 1);
    }
    if (pin_sw_ >= 0 && digitalRead(pin_sw_) == LOW) {
        out |= (1U << 2);
    }
    return out;
}
