#pragma once

#include <stdint.h>
#include "input_logic.h"

typedef Mt6701Decoded_t Mt6701Reading_t;

class Mt6701Driver {
public:
    Mt6701Driver() = default;
    void begin(int8_t sck_pin, int8_t miso_pin, const int8_t cs_pins[4]);
    Mt6701Reading_t read_channel(uint8_t ch);

private:
    int8_t cs_pins_[4] = {-1, -1, -1, -1};
    bool   initialized_ = false;
};
