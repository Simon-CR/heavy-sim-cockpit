#include "usb_hub/dongle_usb.h"

#include <Arduino.h>
#include <USB.h>
#include <string.h>

#include "esp32-hal-tinyusb.h"
#include "class/hid/hid_device.h"
#include "hid_descriptors.h"

namespace {

CockpitHidStickReport_t   s_stick_reports[2] = {};
CockpitHidConsoleReport_t s_console_report   = {};

uint16_t load_three_hid_descriptors(uint8_t* dst, uint8_t* itf) {
    const uint8_t str_left    = tinyusb_add_string_descriptor("HeavySim Left Stick");
    const uint8_t str_right   = tinyusb_add_string_descriptor("HeavySim Right Stick");
    const uint8_t str_console = tinyusb_add_string_descriptor("HeavySim Side Console");

    const uint8_t ep0 = tinyusb_get_free_in_endpoint();
    const uint8_t ep1 = tinyusb_get_free_in_endpoint();
    const uint8_t ep2 = tinyusb_get_free_in_endpoint();
    if (ep0 == 0 || ep1 == 0 || ep2 == 0) {
        return 0;
    }

    const uint8_t desc[3 * TUD_HID_DESC_LEN] = {
        TUD_HID_DESCRIPTOR((uint8_t)(*itf + 0), str_left, HID_ITF_PROTOCOL_NONE,
                           sizeof(kHidDescStick), (uint8_t)(0x80U | ep0), 16, 4),
        TUD_HID_DESCRIPTOR((uint8_t)(*itf + 1), str_right, HID_ITF_PROTOCOL_NONE,
                           sizeof(kHidDescStick), (uint8_t)(0x80U | ep1), 16, 4),
        TUD_HID_DESCRIPTOR((uint8_t)(*itf + 2), str_console, HID_ITF_PROTOCOL_NONE,
                           sizeof(kHidDescConsole), (uint8_t)(0x80U | ep2), 16, 4)
    };

    *itf = (uint8_t)(*itf + 3);
    memcpy(dst, desc, sizeof(desc));
    return sizeof(desc);
}

}  // namespace

extern "C" uint8_t const* tud_hid_descriptor_report_cb(uint8_t instance) {
    switch (instance) {
        case 0:  return kHidDescStick;
        case 1:  return kHidDescStick;
        case 2:  return kHidDescConsole;
        default: return nullptr;
    }
}

extern "C" uint16_t tud_hid_get_report_cb(uint8_t instance, uint8_t report_id,
                                          hid_report_type_t report_type,
                                          uint8_t* buffer, uint16_t reqlen) {
    (void)report_id;
    if (report_type != HID_REPORT_TYPE_INPUT || !buffer) {
        return 0;
    }
    if (instance < 2) {
        uint16_t n = (reqlen < sizeof(CockpitHidStickReport_t))
                         ? reqlen
                         : (uint16_t)sizeof(CockpitHidStickReport_t);
        memcpy(buffer, &s_stick_reports[instance], n);
        return n;
    }
    if (instance == 2) {
        uint16_t n = (reqlen < sizeof(CockpitHidConsoleReport_t))
                         ? reqlen
                         : (uint16_t)sizeof(CockpitHidConsoleReport_t);
        memcpy(buffer, &s_console_report, n);
        return n;
    }
    return 0;
}

extern "C" void tud_hid_set_report_cb(uint8_t instance, uint8_t report_id,
                                      hid_report_type_t report_type,
                                      uint8_t const* buffer, uint16_t bufsize) {
    (void)instance;
    (void)report_id;
    (void)report_type;
    (void)buffer;
    (void)bufsize;
}

namespace DongleUsb {

bool begin() {
    memset(s_stick_reports, 0, sizeof(s_stick_reports));
    memset(&s_console_report, 0, sizeof(s_console_report));

    if (tinyusb_enable_interface(USB_INTERFACE_HID, 3 * TUD_HID_DESC_LEN, load_three_hid_descriptors) != ESP_OK) {
        return false;
    }

    USB.VID(COCKPIT_USB_VID);
    USB.PID(COCKPIT_USB_PID);
    USB.manufacturerName(COCKPIT_USB_MANUFACTURER);
    USB.productName(COCKPIT_USB_PRODUCT);
    USB.serialNumber("__MAC__");
    USB.firmwareVersion(0x0100);
    return USB.begin();
}

bool mounted() {
    return (bool)USB;
}

bool send_stick_report(uint8_t unit_id, const int16_t axes[4], uint32_t buttons) {
    if (unit_id != UNIT_ID_LEFT && unit_id != UNIT_ID_RIGHT) {
        return false;
    }
    const uint8_t inst = (uint8_t)(unit_id - 1);
    for (int i = 0; i < 4; ++i) {
        s_stick_reports[inst].axes[i] = axes[i];
    }
    s_stick_reports[inst].buttons = buttons;

    if (!tud_hid_n_ready(inst)) {
        return false;
    }
    return tud_hid_n_report(inst, 0, &s_stick_reports[inst], sizeof(CockpitHidStickReport_t));
}

bool send_console_report(const int16_t axes[3], uint32_t buttons) {
    for (int i = 0; i < 3; ++i) {
        s_console_report.axes[i] = axes[i];
    }
    s_console_report.buttons = buttons;

    if (!tud_hid_n_ready(2)) {
        return false;
    }
    return tud_hid_n_report(2, 0, &s_console_report, sizeof(CockpitHidConsoleReport_t));
}

}  // namespace DongleUsb
