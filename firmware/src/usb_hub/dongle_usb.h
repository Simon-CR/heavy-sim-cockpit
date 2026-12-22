#pragma once

#include <stdint.h>
#include "cockpit_protocol.h"

namespace DongleUsb {

// Registers 3 independent TinyUSB HID interfaces (Left Stick, Right Stick, Side Console)
// and initializes TinyUSB composite device with PID 0x4854.
bool begin();

bool mounted();
bool send_stick_report(uint8_t unit_id, const int16_t axes[4], uint32_t buttons);
bool send_console_report(const int16_t axes[3], uint32_t buttons);

}  // namespace DongleUsb
