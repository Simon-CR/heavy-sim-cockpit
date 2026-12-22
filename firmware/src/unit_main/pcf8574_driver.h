#pragma once

#include <stdint.h>

class Pcf8574Driver {
public:
    Pcf8574Driver() = default;
    void begin(int8_t sda_pin, int8_t scl_pin);
    bool probe(uint8_t addr);

    // Reads active-low inputs and returns pressed bits (1 = active/closed to GND).
    // Returns 0x00 if device does not ACK.
    uint8_t read_active_low(uint8_t addr, bool* out_present = nullptr);

private:
    bool initialized_ = false;
};
