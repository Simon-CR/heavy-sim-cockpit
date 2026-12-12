#include "mt6701_driver.h"

#include <Arduino.h>
#include <SPI.h>

namespace {
SPIClass s_mt_spi(FSPI);
}

void Mt6701Driver::begin(int8_t sck_pin, int8_t miso_pin, const int8_t cs_pins[4]) {
    for (int i = 0; i < 4; ++i) {
        cs_pins_[i] = cs_pins[i];
        if (cs_pins_[i] >= 0) {
            pinMode(cs_pins_[i], OUTPUT);
            digitalWrite(cs_pins_[i], HIGH);
        }
    }
    s_mt_spi.begin(sck_pin, miso_pin, -1, -1);
    initialized_ = true;
}

Mt6701Reading_t Mt6701Driver::read_channel(uint8_t ch) {
    Mt6701Reading_t res = {0, 0, 0, false, true, "Sensor Offline"};
    if (!initialized_ || ch >= 4 || cs_pins_[ch] < 0) {
        return res;
    }

    uint8_t b0 = 0, b1 = 0, b2 = 0;
    s_mt_spi.beginTransaction(SPISettings(1000000UL, MSBFIRST, SPI_MODE1));
    digitalWrite(cs_pins_[ch], LOW);
    delayMicroseconds(1);
    b0 = s_mt_spi.transfer(0x00);
    b1 = s_mt_spi.transfer(0x00);
    b2 = s_mt_spi.transfer(0x00);
    digitalWrite(cs_pins_[ch], HIGH);
    s_mt_spi.endTransaction();

    const uint32_t frame = ((uint32_t)b0 << 16) | ((uint32_t)b1 << 8) | (uint32_t)b2;
    return mt6701_decode_frame(frame);
}
