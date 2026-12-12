#include "pcf8574_driver.h"

#include <Arduino.h>
#include <Wire.h>

void Pcf8574Driver::begin(int8_t sda_pin, int8_t scl_pin) {
    Wire.begin(sda_pin, scl_pin, 100000UL);
    Wire.setTimeOut(5);
    initialized_ = true;
}

bool Pcf8574Driver::probe(uint8_t addr) {
    if (!initialized_) return false;
    Wire.beginTransmission(addr);
    return Wire.endTransmission() == 0;
}

uint8_t Pcf8574Driver::read_active_low(uint8_t addr, bool* out_present) {
    if (!initialized_) {
        if (out_present) *out_present = false;
        return 0;
    }
    uint8_t count = Wire.requestFrom(addr, (uint8_t)1);
    if (count != 1 || !Wire.available()) {
        if (out_present) *out_present = false;
        return 0;
    }
    if (out_present) *out_present = true;
    uint8_t raw = (uint8_t)Wire.read();
    return (uint8_t)(~raw);
}
