/*
 * TinyUSB Multi-Interface HID Device Class Driver (CFG_TUD_HID = 3) for dongle_rx.
 * Overrides hid_device.c.obj from precompiled libarduino_tinyusb.a so 3 independent
 * USB HID interfaces (Left Stick, Right Stick, Side Console) enumerate cleanly.
 *
 * Based on TinyUSB MIT-licensed HID device driver (Copyright Ha Thach).
 */

#include "tusb_option.h"

#ifdef CFG_TUD_HID_MULTI
#undef CFG_TUD_HID
#define CFG_TUD_HID CFG_TUD_HID_MULTI
#endif

#if (CFG_TUD_ENABLED && CFG_TUD_HID)

#include "device/usbd.h"
#include "device/usbd_pvt.h"
#include "class/hid/hid_device.h"

#include <string.h>

typedef struct {
    uint8_t  itf_num;
    uint8_t  ep_in;
    uint8_t  ep_out;
    uint8_t  itf_protocol;
    uint8_t  protocol_mode;
    uint8_t  idle_rate;
    uint16_t report_desc_len;

    CFG_TUSB_MEM_ALIGN uint8_t epin_buf[CFG_TUD_HID_EP_BUFSIZE];
    CFG_TUSB_MEM_ALIGN uint8_t epout_buf[CFG_TUD_HID_EP_BUFSIZE];

    tusb_hid_descriptor_hid_t const* hid_descriptor;
} hidd_interface_t;

CFG_TUSB_MEM_SECTION static hidd_interface_t _hidd_itf[CFG_TUD_HID];

static uint8_t get_index_by_itfnum(uint8_t itf_num) {
    for (uint8_t i = 0; i < CFG_TUD_HID; i++) {
        if (itf_num == _hidd_itf[i].itf_num &&
            (_hidd_itf[i].ep_in != 0 || _hidd_itf[i].ep_out != 0)) {
            return i;
        }
    }
    return 0xFF;
}

bool tud_hid_n_ready(uint8_t instance) {
    TU_VERIFY(instance < CFG_TUD_HID);
    uint8_t const ep_in = _hidd_itf[instance].ep_in;
    return tud_mounted() && (ep_in != 0) && !usbd_edpt_busy(0, ep_in);
}

uint8_t tud_hid_n_interface_protocol(uint8_t instance) {
    TU_VERIFY(instance < CFG_TUD_HID, 0);
    return _hidd_itf[instance].itf_protocol;
}

uint8_t tud_hid_n_get_protocol(uint8_t instance) {
    TU_VERIFY(instance < CFG_TUD_HID, 0);
    return _hidd_itf[instance].protocol_mode;
}

bool tud_hid_n_report(uint8_t instance, uint8_t report_id, void const* report, uint16_t len) {
    TU_VERIFY(instance < CFG_TUD_HID);
    hidd_interface_t* p_hid = &_hidd_itf[instance];

    TU_VERIFY(p_hid->ep_in != 0 && tud_mounted());
    TU_VERIFY(usbd_edpt_claim(0, p_hid->ep_in));

    if (report_id) {
        TU_VERIFY((len + 1) <= CFG_TUD_HID_EP_BUFSIZE);
        p_hid->epin_buf[0] = report_id;
        memcpy(p_hid->epin_buf + 1, report, len);
        len++;
    } else {
        TU_VERIFY(len <= CFG_TUD_HID_EP_BUFSIZE);
        memcpy(p_hid->epin_buf, report, len);
    }

    return usbd_edpt_xfer(0, p_hid->ep_in, p_hid->epin_buf, len);
}

bool tud_hid_n_keyboard_report(uint8_t instance, uint8_t report_id, uint8_t modifier, uint8_t keycode[6]) {
    hid_keyboard_report_t report;
    report.modifier = modifier;
    report.reserved = 0;
    if (keycode) {
        memcpy(report.keycode, keycode, sizeof(report.keycode));
    } else {
        memset(report.keycode, 0, sizeof(report.keycode));
    }
    return tud_hid_n_report(instance, report_id, &report, sizeof(report));
}

bool tud_hid_n_mouse_report(uint8_t instance, uint8_t report_id, uint8_t buttons, int8_t x, int8_t y, int8_t vertical, int8_t horizontal) {
    hid_mouse_report_t report = {
        .buttons = buttons,
        .x       = x,
        .y       = y,
        .wheel   = vertical,
        .pan     = horizontal
    };
    return tud_hid_n_report(instance, report_id, &report, sizeof(report));
}

bool tud_hid_n_gamepad_report(uint8_t instance, uint8_t report_id, int8_t x, int8_t y, int8_t z, int8_t rz, int8_t rx, int8_t ry, uint8_t hat, uint32_t buttons) {
    hid_gamepad_report_t report = {
        .x       = x,
        .y       = y,
        .z       = z,
        .rz      = rz,
        .rx      = rx,
        .ry      = ry,
        .hat     = hat,
        .buttons = buttons
    };
    return tud_hid_n_report(instance, report_id, &report, sizeof(report));
}

void hidd_init(void) {
    memset(_hidd_itf, 0, sizeof(_hidd_itf));
}

void hidd_reset(uint8_t rhport) {
    (void)rhport;
    memset(_hidd_itf, 0, sizeof(_hidd_itf));
}

uint16_t hidd_open(uint8_t rhport, tusb_desc_interface_t const* desc_intf, uint16_t max_len) {
    TU_VERIFY(TUSB_CLASS_HID == desc_intf->bInterfaceClass, 0);

    uint16_t const drv_len = (uint16_t)(sizeof(tusb_desc_interface_t) +
                                        sizeof(tusb_hid_descriptor_hid_t) +
                                        desc_intf->bNumEndpoints * sizeof(tusb_desc_endpoint_t));
    TU_VERIFY(max_len >= drv_len, 0);

    hidd_interface_t* p_hid = NULL;
    for (uint8_t i = 0; i < CFG_TUD_HID; i++) {
        if (_hidd_itf[i].ep_in == 0 && _hidd_itf[i].ep_out == 0) {
            p_hid = &_hidd_itf[i];
            break;
        }
    }
    TU_VERIFY(p_hid != NULL, 0);

    uint8_t const* p_desc = (uint8_t const*)desc_intf;

    // 1. Interface descriptor
    p_desc = tu_desc_next(p_desc);

    // 2. HID descriptor
    p_hid->hid_descriptor = (tusb_hid_descriptor_hid_t const*)p_desc;
    TU_VERIFY(HID_DESC_TYPE_HID == p_hid->hid_descriptor->bDescriptorType, 0);
    p_desc = tu_desc_next(p_desc);

    // 3. Endpoint descriptors (1 IN or 1 IN + 1 OUT)
    TU_VERIFY(usbd_open_edpt_pair(rhport, p_desc, desc_intf->bNumEndpoints, TUSB_XFER_INTERRUPT, &p_hid->ep_out, &p_hid->ep_in), 0);

    if (desc_intf->bInterfaceSubClass == HID_SUBCLASS_BOOT) {
        p_hid->itf_protocol = desc_intf->bInterfaceProtocol;
    }

    p_hid->protocol_mode   = HID_PROTOCOL_REPORT;
    p_hid->itf_num         = desc_intf->bInterfaceNumber;
    p_hid->report_desc_len = p_hid->hid_descriptor->wReportLength;

    if (p_hid->ep_out) {
        TU_VERIFY(usbd_edpt_xfer(rhport, p_hid->ep_out, p_hid->epout_buf, sizeof(p_hid->epout_buf)), 0);
    }

    return drv_len;
}

bool hidd_control_xfer_cb(uint8_t rhport, uint8_t stage, tusb_control_request_t const* request) {
    TU_VERIFY(request->bmRequestType_bit.recipient == TUSB_REQ_RCPT_INTERFACE);

    uint8_t const hid_itf = get_index_by_itfnum((uint8_t)request->wIndex);
    TU_VERIFY(hid_itf < CFG_TUD_HID);
    hidd_interface_t* p_hid = &_hidd_itf[hid_itf];

    if (request->bmRequestType_bit.type == TUSB_REQ_TYPE_STANDARD) {
        if (stage == CONTROL_STAGE_SETUP) {
            uint8_t const desc_type = tu_u16_high(request->wValue);
            if (desc_type == HID_DESC_TYPE_HID) {
                TU_VERIFY(p_hid->hid_descriptor != NULL);
                return tud_control_xfer(rhport, request, (void*)(uintptr_t)p_hid->hid_descriptor, p_hid->hid_descriptor->bLength);
            } else if (desc_type == HID_DESC_TYPE_REPORT) {
                uint8_t const* desc_report = tud_hid_descriptor_report_cb(hid_itf);
                TU_VERIFY(desc_report != NULL);
                return tud_control_xfer(rhport, request, (void*)(uintptr_t)desc_report, p_hid->report_desc_len);
            } else {
                return false;
            }
        }
    } else if (request->bmRequestType_bit.type == TUSB_REQ_TYPE_CLASS) {
        if (request->bRequest == HID_REQ_CONTROL_GET_REPORT) {
            if (stage == CONTROL_STAGE_SETUP) {
                uint8_t const report_type = tu_u16_high(request->wValue);
                uint8_t const report_id   = tu_u16_low(request->wValue);
                uint8_t* report_buf       = p_hid->epin_buf;
                uint16_t req_len          = tu_min16(request->wLength, CFG_TUD_HID_EP_BUFSIZE);
                uint16_t xfer_len         = 0;

                if (report_id != 0) {
                    *report_buf++ = report_id;
                    req_len--;
                    xfer_len++;
                }

                uint16_t const ret_len = tud_hid_get_report_cb(hid_itf, report_id, (hid_report_type_t)report_type, report_buf, req_len);
                if (ret_len == 0) {
                    return false;
                }
                xfer_len += ret_len;
                return tud_control_xfer(rhport, request, p_hid->epin_buf, xfer_len);
            }
        } else if (request->bRequest == HID_REQ_CONTROL_SET_REPORT) {
            if (stage == CONTROL_STAGE_SETUP) {
                TU_VERIFY(request->wLength <= sizeof(p_hid->epout_buf));
                return tud_control_xfer(rhport, request, p_hid->epout_buf, request->wLength);
            } else if (stage == CONTROL_STAGE_ACK) {
                uint8_t const report_type = tu_u16_high(request->wValue);
                uint8_t const report_id   = tu_u16_low(request->wValue);
                uint8_t const* report_buf = p_hid->epout_buf;
                uint16_t report_len       = request->wLength;
                if (report_id != 0 && report_len > 0) {
                    report_buf++;
                    report_len--;
                }
                tud_hid_set_report_cb(hid_itf, report_id, (hid_report_type_t)report_type, report_buf, report_len);
            }
        } else if (request->bRequest == HID_REQ_CONTROL_SET_IDLE) {
            if (stage == CONTROL_STAGE_SETUP) {
                p_hid->idle_rate = tu_u16_high(request->wValue);
                if (tud_hid_set_idle_cb) {
                    TU_VERIFY(tud_hid_set_idle_cb(hid_itf, p_hid->idle_rate));
                }
                return tud_control_status(rhport, request);
            }
        } else if (request->bRequest == HID_REQ_CONTROL_GET_IDLE) {
            if (stage == CONTROL_STAGE_SETUP) {
                return tud_control_xfer(rhport, request, &p_hid->idle_rate, 1);
            }
        } else if (request->bRequest == HID_REQ_CONTROL_GET_PROTOCOL) {
            if (stage == CONTROL_STAGE_SETUP) {
                return tud_control_xfer(rhport, request, &p_hid->protocol_mode, 1);
            }
        } else if (request->bRequest == HID_REQ_CONTROL_SET_PROTOCOL) {
            if (stage == CONTROL_STAGE_SETUP) {
                p_hid->protocol_mode = (uint8_t)request->wValue;
                if (tud_hid_set_protocol_cb) {
                    tud_hid_set_protocol_cb(hid_itf, p_hid->protocol_mode);
                }
                return tud_control_status(rhport, request);
            }
        } else {
            return false;
        }
    } else {
        return false;
    }

    return true;
}

bool hidd_xfer_cb(uint8_t rhport, uint8_t ep_addr, xfer_result_t result, uint32_t xferred_bytes) {
    (void)result;

    uint8_t instance = 0;
    hidd_interface_t* p_hid = _hidd_itf;
    for (; instance < CFG_TUD_HID; instance++, p_hid++) {
        if (ep_addr == p_hid->ep_out || ep_addr == p_hid->ep_in) {
            break;
        }
    }
    TU_VERIFY(instance < CFG_TUD_HID);

    if (ep_addr == p_hid->ep_in) {
        if (tud_hid_report_complete_cb) {
            tud_hid_report_complete_cb(instance, p_hid->epin_buf, (uint16_t)xferred_bytes);
        }
    } else {
        tud_hid_set_report_cb(instance, 0, HID_REPORT_TYPE_INVALID, p_hid->epout_buf, (uint16_t)xferred_bytes);
        TU_VERIFY(usbd_edpt_xfer(rhport, p_hid->ep_out, p_hid->epout_buf, sizeof(p_hid->epout_buf)));
    }

    return true;
}

#endif
