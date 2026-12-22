#pragma once

#include <stdint.h>
#include <stddef.h>

// USB HID Report Descriptors for heavy-sim-cockpit.
// - Dongle exposes 3 INDEPENDENT USB HID interfaces (no Report IDs).
// - Each unit's Wired USB-C HID exposes its matching 16-bit joystick descriptor (no Report ID).
// - BLE HID Gamepad fallback uses Report ID 1 (GATT HID characteristic convention).

#define HID_STICK_REPORT_DESC_BODY \
    0x05, 0x01,        /* Usage Page (Generic Desktop) */ \
    0x09, 0x04,        /* Usage (Joystick) */ \
    0xA1, 0x01,        /* Collection (Application) */ \
    /* 4x 16-bit signed axes: X, Y, Rx, Ry (-32767..+32767) */ \
    0x05, 0x01,        /*   Usage Page (Generic Desktop) */ \
    0x09, 0x30,        /*   Usage (X) */ \
    0x09, 0x31,        /*   Usage (Y) */ \
    0x09, 0x33,        /*   Usage (Rx) */ \
    0x09, 0x34,        /*   Usage (Ry) */ \
    0x16, 0x01, 0x80,  /*   Logical Minimum (-32767) */ \
    0x26, 0xFF, 0x7F,  /*   Logical Maximum (+32767) */ \
    0x36, 0x01, 0x80,  /*   Physical Minimum (-32767) */ \
    0x46, 0xFF, 0x7F,  /*   Physical Maximum (+32767) */ \
    0x75, 0x10,        /*   Report Size (16) */ \
    0x95, 0x04,        /*   Report Count (4) */ \
    0x81, 0x02,        /*   Input (Data, Var, Abs) */ \
    /* 32 Buttons (4 bytes) */ \
    0x05, 0x09,        /*   Usage Page (Button) */ \
    0x19, 0x01,        /*   Usage Minimum (1) */ \
    0x29, 0x20,        /*   Usage Maximum (32) */ \
    0x15, 0x00,        /*   Logical Minimum (0) */ \
    0x25, 0x01,        /*   Logical Maximum (1) */ \
    0x75, 0x01,        /*   Report Size (1) */ \
    0x95, 0x20,        /*   Report Count (32) */ \
    0x81, 0x02,        /*   Input (Data, Var, Abs) */ \
    0xC0               /* End Collection */

#define HID_CONSOLE_REPORT_DESC_BODY \
    0x05, 0x01,        /* Usage Page (Generic Desktop) */ \
    0x09, 0x04,        /* Usage (Joystick) */ \
    0xA1, 0x01,        /* Collection (Application) */ \
    /* 3x 16-bit signed axes: Z (Throttle), Rx (Aux1), Ry (Aux2) (-32767..+32767) */ \
    0x05, 0x01,        /*   Usage Page (Generic Desktop) */ \
    0x09, 0x32,        /*   Usage (Z) */ \
    0x09, 0x33,        /*   Usage (Rx) */ \
    0x09, 0x34,        /*   Usage (Ry) */ \
    0x16, 0x01, 0x80,  /*   Logical Minimum (-32767) */ \
    0x26, 0xFF, 0x7F,  /*   Logical Maximum (+32767) */ \
    0x36, 0x01, 0x80,  /*   Physical Minimum (-32767) */ \
    0x46, 0xFF, 0x7F,  /*   Physical Maximum (+32767) */ \
    0x75, 0x10,        /*   Report Size (16) */ \
    0x95, 0x03,        /*   Report Count (3) */ \
    0x81, 0x02,        /*   Input (Data, Var, Abs) */ \
    /* 32 Buttons (4 bytes) */ \
    0x05, 0x09,        /*   Usage Page (Button) */ \
    0x19, 0x01,        /*   Usage Minimum (1) */ \
    0x29, 0x20,        /*   Usage Maximum (32) */ \
    0x15, 0x00,        /*   Logical Minimum (0) */ \
    0x25, 0x01,        /*   Logical Maximum (1) */ \
    0x75, 0x01,        /*   Report Size (1) */ \
    0x95, 0x20,        /*   Report Count (32) */ \
    0x81, 0x02,        /*   Input (Data, Var, Abs) */ \
    0xC0               /* End Collection */

// USB HID descriptors (NO Report ID)
static const uint8_t kHidDescStick[] = { HID_STICK_REPORT_DESC_BODY };
static const uint8_t kHidDescConsole[] = { HID_CONSOLE_REPORT_DESC_BODY };

// BLE GATT HID descriptors (with Report ID 1 inside Collection Application)
static const uint8_t kBleHidDescStick[] = {
    0x05, 0x01, 0x09, 0x04, 0xA1, 0x01,
    0x85, 0x01,  /* Report ID (1) */
    0x05, 0x01, 0x09, 0x30, 0x09, 0x31, 0x09, 0x33, 0x09, 0x34,
    0x16, 0x01, 0x80, 0x26, 0xFF, 0x7F,
    0x36, 0x01, 0x80, 0x46, 0xFF, 0x7F,
    0x75, 0x10, 0x95, 0x04, 0x81, 0x02,
    0x05, 0x09, 0x19, 0x01, 0x29, 0x20,
    0x15, 0x00, 0x25, 0x01, 0x75, 0x01, 0x95, 0x20, 0x81, 0x02,
    0xC0
};

static const uint8_t kBleHidDescConsole[] = {
    0x05, 0x01, 0x09, 0x04, 0xA1, 0x01,
    0x85, 0x01,  /* Report ID (1) */
    0x05, 0x01, 0x09, 0x32, 0x09, 0x33, 0x09, 0x34,
    0x16, 0x01, 0x80, 0x26, 0xFF, 0x7F,
    0x36, 0x01, 0x80, 0x46, 0xFF, 0x7F,
    0x75, 0x10, 0x95, 0x03, 0x81, 0x02,
    0x05, 0x09, 0x19, 0x01, 0x29, 0x20,
    0x15, 0x00, 0x25, 0x01, 0x75, 0x01, 0x95, 0x20, 0x81, 0x02,
    0xC0
};
