#include <Arduino.h>
#include <WiFi.h>
#include <esp_heap_caps.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <lvgl.h>
#include <stdio.h>
#include <string.h>

#include "axis_shaping.h"
#include "cockpit_protocol.h"
#include "common/pairing_nvs.h"
#include "lgfx_waveshare_7in.hpp"

namespace {

// Grounded Earth Palette
static constexpr uint32_t COL_BG         = 0x1F1914UL;
static constexpr uint32_t COL_CARD       = 0x2B2118UL;
static constexpr uint32_t COL_CTRL_BG    = 0x382B21UL;
static constexpr uint32_t COL_BORDER     = 0x4A3C31UL;
static constexpr uint32_t COL_TEXT       = 0xEFE9DEUL;
static constexpr uint32_t COL_MUTED      = 0xB5A695UL;
static constexpr uint32_t COL_TERRACOTTA = 0xB85D3BUL;
static constexpr uint32_t COL_SAGE       = 0x4F6F52UL;
static constexpr uint32_t COL_AMBER      = 0xC2882AUL;

static constexpr uint8_t  kVirtualSwitchCount = 12;
static const uint8_t      kBroadcastMac[6]    = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

struct VirtualSwitchDef_t {
    const char* label;
    bool        latching;
};

static const VirtualSwitchDef_t kVehicleSwitches[VEHICLE_PROFILE_COUNT][kVirtualSwitchCount] = {
    // 0: EXCAVATOR
    {
        {"WORK LIGHTS",   true},
        {"BEACON",        true},
        {"WIPER",         true},
        {"HYD LOCK",      true},
        {"AUTO IDLE",     true},
        {"POWER BOOST",   false},
        {"SWING BRAKE",   true},
        {"TRAVEL HI/LO",  true},
        {"QUICK COUPLER", false},
        {"HAMMER / AUX",  true},
        {"HORN",          false},
        {"CAM / VIEW",    false}
    },
    // 1: BULLDOZER
    {
        {"WORK LIGHTS",   true},
        {"BEACON",        true},
        {"WIPER",         true},
        {"BLADE FLOAT",   true},
        {"BLADE SHAKE",   false},
        {"BLADE PITCH",   true},
        {"RIPPER ENGAGE", true},
        {"AUTO GRADE",    true},
        {"WINCH FREE",    true},
        {"DECEL / KICK",  false},
        {"HORN",          false},
        {"CAM / VIEW",    false}
    },
    // 2: WHEEL LOADER
    {
        {"WORK LIGHTS",   true},
        {"BEACON",        true},
        {"WIPER",         true},
        {"RIDE CONTROL",  true},
        {"DIFF LOCK",     true},
        {"4WD / AWD",     true},
        {"RETURN TO DIG", false},
        {"BOOM FLOAT",    true},
        {"QUICK COUPLER", false},
        {"KICKDOWN",      false},
        {"HORN",          false},
        {"CAM / VIEW",    false}
    }
};

LGFX_Waveshare7 s_gfx;
lv_disp_draw_buf_t s_draw_buf;
lv_color_t*        s_disp_buf = nullptr;

UnitConfig_t       s_cfg = {};
uint8_t            s_active_profile       = VEHICLE_EXCAVATOR;
uint32_t           s_virtual_buttons      = 0;
uint8_t            s_seq                  = 0;
bool               s_tx_dirty             = true;
uint32_t           s_last_tx_ms           = 0;
uint32_t           s_profile_burst_until  = 0;
uint32_t           s_mode_hold_until_ms   = 0;
uint32_t           s_last_ui_ms           = 0;

volatile bool      s_pairing_active       = false;
uint32_t           s_pairing_until_ms     = 0;

portMUX_TYPE             s_rx_mux         = portMUX_INITIALIZER_UNLOCKED;
CockpitTelemetryPacket_t s_latest_tel     = {};
uint32_t                 s_latest_tel_ms  = 0;
bool                     s_has_tel        = false;
bool                     s_save_cfg_req   = false;

// UI Handles
lv_obj_t* s_mode_btns[VEHICLE_PROFILE_COUNT] = {};
lv_obj_t* s_pill_left    = nullptr;
lv_obj_t* s_lbl_left     = nullptr;
lv_obj_t* s_pill_right   = nullptr;
lv_obj_t* s_lbl_right    = nullptr;
lv_obj_t* s_pill_link    = nullptr;
lv_obj_t* s_lbl_link     = nullptr;
lv_obj_t* s_btn_pair     = nullptr;
lv_obj_t* s_lbl_pair     = nullptr;

lv_obj_t* s_cont_levers  = nullptr;
lv_obj_t* s_bar_levers[3] = {};
lv_obj_t* s_lbl_levers[3] = {};
lv_obj_t* s_lbl_curve_title = nullptr;
lv_obj_t* s_lbl_curve_badge = nullptr;
lv_obj_t* s_lbl_curve_spec  = nullptr;

lv_obj_t* s_cont_tel     = nullptr;
lv_obj_t* s_lbl_speed    = nullptr;
lv_obj_t* s_lbl_gear     = nullptr;
lv_obj_t* s_lbl_rpm      = nullptr;
lv_obj_t* s_bar_rpm      = nullptr;
lv_obj_t* s_lbl_temp     = nullptr;
lv_obj_t* s_lbl_fuel     = nullptr;
lv_obj_t* s_bar_fuel     = nullptr;

lv_obj_t* s_sw_btns[kVirtualSwitchCount]      = {};
lv_obj_t* s_sw_labels[kVirtualSwitchCount]    = {};
lv_obj_t* s_sw_sublabels[kVirtualSwitchCount] = {};

void ensure_espnow_peer(const uint8_t mac[6]) {
    if (esp_now_is_peer_exist(mac)) {
        return;
    }
    esp_now_peer_info_t peer = {};
    memcpy(peer.peer_addr, mac, 6);
    peer.channel = 0;
    peer.encrypt = false;
    esp_now_add_peer(&peer);
}

void on_display_espnow_recv(const uint8_t* mac_addr, const uint8_t* data, int data_len) {
    if (!mac_addr || !data) {
        return;
    }

    if (data_len == (int)sizeof(CockpitPacket_t) && cockpit_packet_validate(data, (size_t)data_len)) {
        CockpitPacket_t pkt;
        memcpy(&pkt, data, sizeof(pkt));
        if (s_pairing_active && pkt.unit_id == UNIT_ID_DISPLAY && (pkt.flags & PKT_FLAG_PAIRING) != 0U) {
            portENTER_CRITICAL(&s_rx_mux);
            memcpy(s_cfg.dongle_mac, mac_addr, 6);
            s_cfg.has_dongle_mac = true;
            s_pairing_active     = false;
            s_save_cfg_req       = true;
            portEXIT_CRITICAL(&s_rx_mux);
            ensure_espnow_peer(mac_addr);
        }
        return;
    }

    if (data_len == (int)sizeof(CockpitTelemetryPacket_t) && cockpit_telemetry_validate(data, (size_t)data_len)) {
        if (s_cfg.has_dongle_mac && memcmp(mac_addr, s_cfg.dongle_mac, 6) != 0) {
            return;
        }
        CockpitTelemetryPacket_t tel;
        memcpy(&tel, data, sizeof(tel));
        portENTER_CRITICAL(&s_rx_mux);
        s_latest_tel    = tel;
        s_latest_tel_ms = millis();
        s_has_tel       = true;
        portEXIT_CRITICAL(&s_rx_mux);
    }
}

void my_disp_flush(lv_disp_drv_t* disp, const lv_area_t* area, lv_color_t* color_p) {
    const uint32_t w = (uint32_t)(area->x2 - area->x1 + 1);
    const uint32_t h = (uint32_t)(area->y2 - area->y1 + 1);
    s_gfx.pushImage(area->x1, area->y1, w, h, (lgfx::rgb565_t*)&color_p->full);
    lv_disp_flush_ready(disp);
}

void my_touchpad_read(lv_indev_drv_t* indev_driver, lv_indev_data_t* data) {
    (void)indev_driver;
    uint16_t tx = 0, ty = 0;
    if (s_gfx.getTouch(&tx, &ty)) {
        data->state   = LV_INDEV_STATE_PR;
        data->point.x = (lv_coord_t)tx;
        data->point.y = (lv_coord_t)ty;
    } else {
        data->state = LV_INDEV_STATE_REL;
    }
}

void refresh_switch_styles_and_labels() {
    const uint8_t prof = (s_active_profile < VEHICLE_PROFILE_COUNT) ? s_active_profile : 0U;

    for (uint8_t p = 0; p < VEHICLE_PROFILE_COUNT; ++p) {
        if (!s_mode_btns[p]) continue;
        const bool active = (p == prof);
        lv_obj_set_style_bg_color(s_mode_btns[p],
                                  lv_color_hex(active ? COL_TERRACOTTA : COL_CTRL_BG), 0);
        lv_obj_set_style_border_color(s_mode_btns[p],
                                      lv_color_hex(active ? COL_TEXT : COL_BORDER), 0);
    }

    if (s_lbl_curve_title && s_lbl_curve_badge && s_lbl_curve_spec) {
        if (prof == VEHICLE_DOZER) {
            lv_label_set_text(s_lbl_curve_title, "BULLDOZER");
            lv_label_set_text(s_lbl_curve_badge, "LINEAR TRACK");
            lv_label_set_text(s_lbl_curve_spec, "Tracks: 4% DZ / 10% Exp\nBlade:  2% DZ / 30% Exp");
        } else if (prof == VEHICLE_LOADER) {
            lv_label_set_text(s_lbl_curve_title, "WHEEL LOADER");
            lv_label_set_text(s_lbl_curve_badge, "PROGR. STEER");
            lv_label_set_text(s_lbl_curve_spec, "Steer:  3% DZ / 45% Exp\nDrive:  4% DZ / 15% Exp");
        } else {
            lv_label_set_text(s_lbl_curve_title, "EXCAVATOR");
            lv_label_set_text(s_lbl_curve_badge, "SOFT S-CURVE");
            lv_label_set_text(s_lbl_curve_spec, "Gimbal: 3% DZ / 25% Exp\nRoller: 3% DZ / 35% Exp");
        }
    }

    for (uint8_t i = 0; i < kVirtualSwitchCount; ++i) {
        if (!s_sw_btns[i]) continue;
        const VirtualSwitchDef_t& def = kVehicleSwitches[prof][i];
        const bool on = ((s_virtual_buttons >> i) & 1UL) != 0UL;

        lv_label_set_text(s_sw_labels[i], def.label);
        lv_label_set_text(s_sw_sublabels[i],
                          def.latching ? (on ? "ON  [LATCH]" : "OFF [LATCH]")
                                       : (on ? "ACTIVE" : "HOLD"));

        lv_obj_set_style_bg_color(s_sw_btns[i],
                                  lv_color_hex(on ? COL_TERRACOTTA : COL_CARD), 0);
        lv_obj_set_style_border_color(s_sw_btns[i],
                                      lv_color_hex(on ? COL_TEXT : COL_BORDER), 0);
        lv_obj_set_style_text_color(s_sw_labels[i],
                                    lv_color_hex(on ? 0xFAF6F0UL : COL_TEXT), 0);
        lv_obj_set_style_text_color(s_sw_sublabels[i],
                                    lv_color_hex(on ? 0xFAF6F0UL : COL_MUTED), 0);
    }
}

void on_mode_tab_clicked(lv_event_t* e) {
    const uint8_t p = (uint8_t)(uintptr_t)lv_event_get_user_data(e);
    if (p >= VEHICLE_PROFILE_COUNT) return;

    const uint32_t now_ms = millis();
    if (p != s_active_profile) {
        s_active_profile     = p;
        s_cfg.active_profile = p;
        s_virtual_buttons    = 0;  // Clear latched switches when changing machine
        s_save_cfg_req       = true;
    }
    s_profile_burst_until = now_ms + 250U;
    s_mode_hold_until_ms  = now_ms + 450U;
    s_tx_dirty            = true;
    refresh_switch_styles_and_labels();
}

void on_pair_btn_clicked(lv_event_t* e) {
    (void)e;
    const uint32_t now_ms = millis();
    if (s_pairing_active && (int32_t)(s_pairing_until_ms - now_ms) > 0) {
        s_pairing_active   = false;
        s_pairing_until_ms = 0U;
    } else {
        s_pairing_active   = true;
        s_pairing_until_ms = now_ms + 60000U;
    }
    if (s_lbl_pair && s_btn_pair) {
        const bool active = s_pairing_active && (int32_t)(s_pairing_until_ms - now_ms) > 0;
        lv_label_set_text(s_lbl_pair, active ? "PAIRING" : "PAIR");
        lv_obj_set_style_bg_color(s_btn_pair, lv_color_hex(active ? COL_TERRACOTTA : COL_CTRL_BG), 0);
    }
    s_tx_dirty = true;
}

void on_virtual_switch_event(lv_event_t* e) {
    const lv_event_code_t code = lv_event_get_code(e);
    const uint8_t idx = (uint8_t)(uintptr_t)lv_event_get_user_data(e);
    if (idx >= kVirtualSwitchCount) return;

    const uint8_t prof = (s_active_profile < VEHICLE_PROFILE_COUNT) ? s_active_profile : 0U;
    const VirtualSwitchDef_t& def = kVehicleSwitches[prof][idx];
    const uint32_t bit = (1UL << idx);

    bool changed = false;
    if (def.latching) {
        if (code == LV_EVENT_CLICKED) {
            s_virtual_buttons ^= bit;
            changed = true;
        }
    } else {
        if (code == LV_EVENT_PRESSED) {
            if ((s_virtual_buttons & bit) == 0UL) {
                s_virtual_buttons |= bit;
                changed = true;
            }
        } else if (code == LV_EVENT_RELEASED || code == LV_EVENT_PRESS_LOST) {
            if ((s_virtual_buttons & bit) != 0UL) {
                s_virtual_buttons &= ~bit;
                changed = true;
            }
        }
    }

    if (changed) {
        s_tx_dirty = true;
        refresh_switch_styles_and_labels();
    }
}

lv_obj_t* make_pill(lv_obj_t* parent, lv_coord_t x, lv_coord_t y, lv_coord_t w, lv_coord_t h,
                    uint32_t bg_hex, lv_obj_t** out_lbl, const char* init_txt) {
    lv_obj_t* obj = lv_obj_create(parent);
    lv_obj_set_pos(obj, x, y);
    lv_obj_set_size(obj, w, h);
    lv_obj_clear_flag(obj, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(obj, lv_color_hex(bg_hex), 0);
    lv_obj_set_style_border_color(obj, lv_color_hex(COL_BORDER), 0);
    lv_obj_set_style_border_width(obj, 1, 0);
    lv_obj_set_style_radius(obj, 8, 0);
    lv_obj_set_style_pad_all(obj, 0, 0);

    lv_obj_t* lbl = lv_label_create(obj);
    lv_label_set_text(lbl, init_txt);
    lv_obj_set_style_text_font(lbl, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(lbl, lv_color_hex(COL_TEXT), 0);
    lv_obj_center(lbl);
    *out_lbl = lbl;
    return obj;
}

void build_cab_ui() {
    lv_obj_t* scr = lv_scr_act();
    lv_obj_clear_flag(scr, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(scr, lv_color_hex(COL_BG), 0);
    lv_obj_set_style_bg_opa(scr, LV_OPA_COVER, 0);

    // 1. Top Bar (800 x 60 px)
    lv_obj_t* topbar = lv_obj_create(scr);
    lv_obj_set_pos(topbar, 0, 0);
    lv_obj_set_size(topbar, 800, 60);
    lv_obj_clear_flag(topbar, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(topbar, lv_color_hex(COL_CARD), 0);
    lv_obj_set_style_border_color(topbar, lv_color_hex(COL_BORDER), 0);
    lv_obj_set_style_border_width(topbar, 1, 0);
    lv_obj_set_style_border_side(topbar, LV_BORDER_SIDE_BOTTOM, 0);
    lv_obj_set_style_radius(topbar, 0, 0);
    lv_obj_set_style_pad_all(topbar, 0, 0);

    static const char* kModeTitles[VEHICLE_PROFILE_COUNT] = {"EXCAVATOR", "BULLDOZER", "WHEEL LOADER"};
    for (uint8_t p = 0; p < VEHICLE_PROFILE_COUNT; ++p) {
        lv_obj_t* btn = lv_btn_create(topbar);
        lv_obj_set_pos(btn, 8 + p * 150, 7);
        lv_obj_set_size(btn, 142, 46);
        lv_obj_set_style_radius(btn, 8, 0);
        lv_obj_set_style_border_width(btn, 1, 0);
        lv_obj_set_style_shadow_width(btn, 0, 0);
        lv_obj_add_event_cb(btn, on_mode_tab_clicked, LV_EVENT_CLICKED, (void*)(uintptr_t)p);

        lv_obj_t* lbl = lv_label_create(btn);
        lv_label_set_text(lbl, kModeTitles[p]);
        lv_obj_set_style_text_font(lbl, &lv_font_montserrat_14, 0);
        lv_obj_set_style_text_color(lbl, lv_color_hex(COL_TEXT), 0);
        lv_obj_center(lbl);
        s_mode_btns[p] = btn;
    }

    s_pill_left  = make_pill(topbar, 462, 12, 72, 36, COL_CTRL_BG, &s_lbl_left, "L:--");
    s_pill_right = make_pill(topbar, 540, 12, 72, 36, COL_CTRL_BG, &s_lbl_right, "R:--");
    s_pill_link  = make_pill(topbar, 618, 12, 86, 36, COL_AMBER,   &s_lbl_link, "SEARCH");

    s_btn_pair = lv_btn_create(topbar);
    lv_obj_set_pos(s_btn_pair, 712, 9);
    lv_obj_set_size(s_btn_pair, 80, 42);
    lv_obj_set_style_bg_color(s_btn_pair, lv_color_hex(COL_CTRL_BG), 0);
    lv_obj_set_style_border_color(s_btn_pair, lv_color_hex(COL_TERRACOTTA), 0);
    lv_obj_set_style_border_width(s_btn_pair, 2, 0);
    lv_obj_set_style_radius(s_btn_pair, 8, 0);
    lv_obj_set_style_shadow_width(s_btn_pair, 0, 0);
    lv_obj_add_event_cb(s_btn_pair, on_pair_btn_clicked, LV_EVENT_CLICKED, nullptr);
    s_lbl_pair = lv_label_create(s_btn_pair);
    lv_label_set_text(s_lbl_pair, "PAIR");
    lv_obj_set_style_text_font(s_lbl_pair, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(s_lbl_pair, lv_color_hex(COL_TEXT), 0);
    lv_obj_center(s_lbl_pair);

    // 2. Left Telemetry Column (210 x 420 px -> card 196 x 404 px)
    lv_obj_t* left_card = lv_obj_create(scr);
    lv_obj_set_pos(left_card, 8, 68);
    lv_obj_set_size(left_card, 198, 402);
    lv_obj_clear_flag(left_card, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(left_card, lv_color_hex(COL_CARD), 0);
    lv_obj_set_style_border_color(left_card, lv_color_hex(COL_BORDER), 0);
    lv_obj_set_style_border_width(left_card, 1, 0);
    lv_obj_set_style_radius(left_card, 10, 0);
    lv_obj_set_style_pad_all(left_card, 10, 0);

    // 2A. Default Levers & Stick Curve Panel
    s_cont_levers = lv_obj_create(left_card);
    lv_obj_set_pos(s_cont_levers, 0, 0);
    lv_obj_set_size(s_cont_levers, 176, 380);
    lv_obj_clear_flag(s_cont_levers, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_opa(s_cont_levers, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(s_cont_levers, 0, 0);
    lv_obj_set_style_pad_all(s_cont_levers, 0, 0);

    lv_obj_t* hdr_lev = lv_label_create(s_cont_levers);
    lv_label_set_text(hdr_lev, "CAB LEVERS");
    lv_obj_set_pos(hdr_lev, 0, 0);
    lv_obj_set_style_text_font(hdr_lev, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(hdr_lev, lv_color_hex(COL_MUTED), 0);

    static const char* kLeverNames[3] = {"THROTTLE", "AUX LEVER 1", "AUX 2 (OPT)"};
    for (uint8_t i = 0; i < 3; ++i) {
        const lv_coord_t y_base = (lv_coord_t)(28 + i * 54);
        lv_obj_t* n_lbl = lv_label_create(s_cont_levers);
        lv_label_set_text(n_lbl, kLeverNames[i]);
        lv_obj_set_pos(n_lbl, 0, y_base);
        lv_obj_set_style_text_font(n_lbl, &lv_font_montserrat_12, 0);
        lv_obj_set_style_text_color(n_lbl, lv_color_hex(COL_TEXT), 0);

        lv_obj_t* p_lbl = lv_label_create(s_cont_levers);
        lv_label_set_text(p_lbl, "50%");
        lv_obj_set_pos(p_lbl, 134, y_base);
        lv_obj_set_style_text_font(p_lbl, &lv_font_montserrat_14, 0);
        lv_obj_set_style_text_color(p_lbl, lv_color_hex(COL_TEXT), 0);
        s_lbl_levers[i] = p_lbl;

        lv_obj_t* bar = lv_bar_create(s_cont_levers);
        lv_obj_set_pos(bar, 0, y_base + 20);
        lv_obj_set_size(bar, 174, 16);
        lv_bar_set_range(bar, 0, 100);
        lv_bar_set_value(bar, 50, LV_ANIM_OFF);
        lv_obj_set_style_bg_color(bar, lv_color_hex(COL_BG), 0);
        lv_obj_set_style_border_color(bar, lv_color_hex(COL_BORDER), 0);
        lv_obj_set_style_border_width(bar, 1, 0);
        lv_obj_set_style_radius(bar, 6, 0);
        lv_obj_set_style_bg_color(bar, lv_color_hex(COL_TERRACOTTA), LV_PART_INDICATOR);
        lv_obj_set_style_radius(bar, 6, LV_PART_INDICATOR);
        s_bar_levers[i] = bar;
    }

    lv_obj_t* div_box = lv_obj_create(s_cont_levers);
    lv_obj_set_pos(div_box, 0, 200);
    lv_obj_set_size(div_box, 176, 176);
    lv_obj_clear_flag(div_box, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(div_box, lv_color_hex(COL_CTRL_BG), 0);
    lv_obj_set_style_border_color(div_box, lv_color_hex(COL_BORDER), 0);
    lv_obj_set_style_border_width(div_box, 1, 0);
    lv_obj_set_style_radius(div_box, 8, 0);
    lv_obj_set_style_pad_all(div_box, 10, 0);

    lv_obj_t* hdr_cur = lv_label_create(div_box);
    lv_label_set_text(hdr_cur, "STICK CURVE");
    lv_obj_set_pos(hdr_cur, 0, 0);
    lv_obj_set_style_text_font(hdr_cur, &lv_font_montserrat_12, 0);
    lv_obj_set_style_text_color(hdr_cur, lv_color_hex(COL_MUTED), 0);

    s_lbl_curve_title = lv_label_create(div_box);
    lv_obj_set_pos(s_lbl_curve_title, 0, 22);
    lv_obj_set_style_text_font(s_lbl_curve_title, &lv_font_montserrat_18, 0);
    lv_obj_set_style_text_color(s_lbl_curve_title, lv_color_hex(COL_TEXT), 0);

    s_lbl_curve_badge = lv_label_create(div_box);
    lv_obj_set_pos(s_lbl_curve_badge, 0, 52);
    lv_obj_set_style_text_font(s_lbl_curve_badge, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(s_lbl_curve_badge, lv_color_hex(COL_TERRACOTTA), 0);

    s_lbl_curve_spec = lv_label_create(div_box);
    lv_obj_set_pos(s_lbl_curve_spec, 0, 84);
    lv_obj_set_size(s_lbl_curve_spec, 156, 70);
    lv_obj_set_style_text_font(s_lbl_curve_spec, &lv_font_montserrat_12, 0);
    lv_obj_set_style_text_color(s_lbl_curve_spec, lv_color_hex(COL_MUTED), 0);

    // 2B. Live Game Telemetry Panel (shown when TEL_FLAG_GAME_TEL_ACTIVE)
    s_cont_tel = lv_obj_create(left_card);
    lv_obj_set_pos(s_cont_tel, 0, 0);
    lv_obj_set_size(s_cont_tel, 176, 380);
    lv_obj_clear_flag(s_cont_tel, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_opa(s_cont_tel, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(s_cont_tel, 0, 0);
    lv_obj_set_style_pad_all(s_cont_tel, 0, 0);
    lv_obj_add_flag(s_cont_tel, LV_OBJ_FLAG_HIDDEN);

    lv_obj_t* hdr_tel = lv_label_create(s_cont_tel);
    lv_label_set_text(hdr_tel, "GAME TELEMETRY");
    lv_obj_set_pos(hdr_tel, 0, 0);
    lv_obj_set_style_text_font(hdr_tel, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(hdr_tel, lv_color_hex(COL_MUTED), 0);

    s_lbl_speed = lv_label_create(s_cont_tel);
    lv_label_set_text(s_lbl_speed, "0.0");
    lv_obj_set_pos(s_lbl_speed, 0, 30);
    lv_obj_set_style_text_font(s_lbl_speed, &lv_font_montserrat_32, 0);
    lv_obj_set_style_text_color(s_lbl_speed, lv_color_hex(COL_TEXT), 0);

    lv_obj_t* lbl_kmh = lv_label_create(s_cont_tel);
    lv_label_set_text(lbl_kmh, "km/h");
    lv_obj_set_pos(lbl_kmh, 118, 44);
    lv_obj_set_style_text_font(lbl_kmh, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(lbl_kmh, lv_color_hex(COL_MUTED), 0);

    lv_obj_t* gear_box = lv_obj_create(s_cont_tel);
    lv_obj_set_pos(gear_box, 0, 88);
    lv_obj_set_size(gear_box, 174, 66);
    lv_obj_clear_flag(gear_box, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(gear_box, lv_color_hex(COL_CTRL_BG), 0);
    lv_obj_set_style_border_color(gear_box, lv_color_hex(COL_TERRACOTTA), 0);
    lv_obj_set_style_border_width(gear_box, 2, 0);
    lv_obj_set_style_radius(gear_box, 8, 0);

    lv_obj_t* gear_cap = lv_label_create(gear_box);
    lv_label_set_text(gear_cap, "GEAR");
    lv_obj_set_pos(gear_cap, 4, 14);
    lv_obj_set_style_text_font(gear_cap, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(gear_cap, lv_color_hex(COL_MUTED), 0);

    s_lbl_gear = lv_label_create(gear_box);
    lv_label_set_text(s_lbl_gear, "N");
    lv_obj_align(s_lbl_gear, LV_ALIGN_RIGHT_MID, -8, 0);
    lv_obj_set_style_text_font(s_lbl_gear, &lv_font_montserrat_28, 0);
    lv_obj_set_style_text_color(s_lbl_gear, lv_color_hex(COL_TEXT), 0);

    s_lbl_rpm = lv_label_create(s_cont_tel);
    lv_label_set_text(s_lbl_rpm, "RPM: 0");
    lv_obj_set_pos(s_lbl_rpm, 0, 176);
    lv_obj_set_style_text_font(s_lbl_rpm, &lv_font_montserrat_16, 0);
    lv_obj_set_style_text_color(s_lbl_rpm, lv_color_hex(COL_TEXT), 0);

    s_bar_rpm = lv_bar_create(s_cont_tel);
    lv_obj_set_pos(s_bar_rpm, 0, 202);
    lv_obj_set_size(s_bar_rpm, 174, 18);
    lv_bar_set_range(s_bar_rpm, 0, 2500);
    lv_obj_set_style_bg_color(s_bar_rpm, lv_color_hex(COL_BG), 0);
    lv_obj_set_style_border_color(s_bar_rpm, lv_color_hex(COL_BORDER), 0);
    lv_obj_set_style_border_width(s_bar_rpm, 1, 0);
    lv_obj_set_style_radius(s_bar_rpm, 6, 0);
    lv_obj_set_style_bg_color(s_bar_rpm, lv_color_hex(COL_TERRACOTTA), LV_PART_INDICATOR);
    lv_obj_set_style_radius(s_bar_rpm, 6, LV_PART_INDICATOR);

    s_lbl_temp = lv_label_create(s_cont_tel);
    lv_label_set_text(s_lbl_temp, "TEMP: -- C");
    lv_obj_set_pos(s_lbl_temp, 0, 246);
    lv_obj_set_style_text_font(s_lbl_temp, &lv_font_montserrat_18, 0);
    lv_obj_set_style_text_color(s_lbl_temp, lv_color_hex(COL_TEXT), 0);

    s_lbl_fuel = lv_label_create(s_cont_tel);
    lv_label_set_text(s_lbl_fuel, "FUEL: --%");
    lv_obj_set_pos(s_lbl_fuel, 0, 294);
    lv_obj_set_style_text_font(s_lbl_fuel, &lv_font_montserrat_16, 0);
    lv_obj_set_style_text_color(s_lbl_fuel, lv_color_hex(COL_TEXT), 0);

    s_bar_fuel = lv_bar_create(s_cont_tel);
    lv_obj_set_pos(s_bar_fuel, 0, 322);
    lv_obj_set_size(s_bar_fuel, 174, 16);
    lv_bar_set_range(s_bar_fuel, 0, 100);
    lv_obj_set_style_bg_color(s_bar_fuel, lv_color_hex(COL_BG), 0);
    lv_obj_set_style_border_color(s_bar_fuel, lv_color_hex(COL_BORDER), 0);
    lv_obj_set_style_border_width(s_bar_fuel, 1, 0);
    lv_obj_set_style_radius(s_bar_fuel, 6, 0);
    lv_obj_set_style_bg_color(s_bar_fuel, lv_color_hex(COL_SAGE), LV_PART_INDICATOR);
    lv_obj_set_style_radius(s_bar_fuel, 6, LV_PART_INDICATOR);

    // 3. Main 80% Virtual Switchboard (3 cols x 4 rows of ~182 x 92 px buttons)
    for (uint8_t i = 0; i < kVirtualSwitchCount; ++i) {
        const uint8_t col = (uint8_t)(i % 3U);
        const uint8_t row = (uint8_t)(i / 3U);
        const lv_coord_t bx = (lv_coord_t)(216 + col * 192);
        const lv_coord_t by = (lv_coord_t)(68 + row * 102);

        lv_obj_t* btn = lv_btn_create(scr);
        lv_obj_set_pos(btn, bx, by);
        lv_obj_set_size(btn, 182, 92);
        lv_obj_set_style_radius(btn, 10, 0);
        lv_obj_set_style_border_width(btn, 2, 0);
        lv_obj_set_style_shadow_width(btn, 0, 0);
        lv_obj_set_style_pad_all(btn, 6, 0);
        lv_obj_add_event_cb(btn, on_virtual_switch_event, LV_EVENT_ALL, (void*)(uintptr_t)i);

        lv_obj_t* lbl = lv_label_create(btn);
        lv_obj_set_width(lbl, 166);
        lv_label_set_long_mode(lbl, LV_LABEL_LONG_WRAP);
        lv_obj_set_style_text_align(lbl, LV_TEXT_ALIGN_CENTER, 0);
        lv_obj_set_style_text_font(lbl, &lv_font_montserrat_18, 0);
        lv_obj_align(lbl, LV_ALIGN_CENTER, 0, -8);

        lv_obj_t* sub = lv_label_create(btn);
        lv_obj_set_style_text_font(sub, &lv_font_montserrat_12, 0);
        lv_obj_align(sub, LV_ALIGN_BOTTOM_MID, 0, -2);

        s_sw_btns[i]      = btn;
        s_sw_labels[i]    = lbl;
        s_sw_sublabels[i] = sub;
    }

    refresh_switch_styles_and_labels();
}

void send_display_packet(uint32_t now_ms) {
    CockpitPacket_t pkt = {};
    pkt.unit_id = UNIT_ID_DISPLAY;
    pkt.seq     = s_seq++;
    pkt.buttons = s_virtual_buttons & 0x0FFFUL;
    pkt.flags   = PKT_FLAG_USB_PWR;

    if (s_pairing_active) {
        pkt.flags |= PKT_FLAG_PAIRING;
    }
    if ((int32_t)(s_profile_burst_until - now_ms) > 0) {
        pkt.flags |= (uint8_t)(PKT_FLAG_PROFILE_CMD | cockpit_flags_pack_profile(s_active_profile));
    }
    cockpit_packet_finalize(&pkt);

    const uint8_t* dest = (s_pairing_active || !s_cfg.has_dongle_mac)
                              ? kBroadcastMac
                              : s_cfg.dongle_mac;
    esp_now_send(dest, (const uint8_t*)&pkt, sizeof(pkt));
}

void update_telemetry_ui(uint32_t now_ms) {
    CockpitTelemetryPacket_t tel = {};
    bool has_tel = false;
    bool save_req = false;

    portENTER_CRITICAL(&s_rx_mux);
    if (s_has_tel && (uint32_t)(now_ms - s_latest_tel_ms) <= 1200U) {
        tel     = s_latest_tel;
        has_tel = true;
    }
    if (s_save_cfg_req) {
        save_req       = true;
        s_save_cfg_req = false;
    }
    portEXIT_CRITICAL(&s_rx_mux);

    if (save_req) {
        CockpitNvs::save_unit_config(s_cfg);
        if (s_cfg.has_dongle_mac) {
            ensure_espnow_peer(s_cfg.dongle_mac);
        }
    }

    if (has_tel &&
        tel.active_profile < VEHICLE_PROFILE_COUNT &&
        (int32_t)(now_ms - s_mode_hold_until_ms) >= 0 &&
        tel.active_profile != s_active_profile) {
        s_active_profile     = tel.active_profile;
        s_cfg.active_profile = tel.active_profile;
        s_virtual_buttons    = 0;
        refresh_switch_styles_and_labels();
    }

    // Pairing button visual feedback
    if (s_pairing_active && (int32_t)(s_pairing_until_ms - now_ms) > 0) {
        lv_label_set_text(s_lbl_pair, "PAIRING");
        lv_obj_set_style_bg_color(s_btn_pair, lv_color_hex(COL_TERRACOTTA), 0);
    } else {
        lv_label_set_text(s_lbl_pair, "PAIR");
        lv_obj_set_style_bg_color(s_btn_pair, lv_color_hex(COL_CTRL_BG), 0);
    }

    char buf[32];
    const bool l_on  = has_tel && ((tel.status_flags & TEL_FLAG_LEFT_ONLINE) != 0U);
    const bool r_on  = has_tel && ((tel.status_flags & TEL_FLAG_RIGHT_ONLINE) != 0U);
    const bool l_mag = has_tel && ((tel.status_flags & TEL_FLAG_LEFT_MAG_WARN) != 0U);
    const bool r_mag = has_tel && ((tel.status_flags & TEL_FLAG_RIGHT_MAG_WARN) != 0U);

    if (l_on) snprintf(buf, sizeof(buf), "L:%u%%", (unsigned)tel.left_batt_pct);
    else      snprintf(buf, sizeof(buf), "L:--");
    lv_label_set_text(s_lbl_left, buf);
    lv_obj_set_style_bg_color(s_pill_left, lv_color_hex(l_mag ? COL_AMBER : COL_CTRL_BG), 0);

    if (r_on) snprintf(buf, sizeof(buf), "R:%u%%", (unsigned)tel.right_batt_pct);
    else      snprintf(buf, sizeof(buf), "R:--");
    lv_label_set_text(s_lbl_right, buf);
    lv_obj_set_style_bg_color(s_pill_right, lv_color_hex(r_mag ? COL_AMBER : COL_CTRL_BG), 0);

    if (l_mag || r_mag) {
        lv_label_set_text(s_lbl_link, "!MAG");
        lv_obj_set_style_bg_color(s_pill_link, lv_color_hex(COL_AMBER), 0);
    } else if (has_tel) {
        lv_label_set_text(s_lbl_link, "LINK");
        lv_obj_set_style_bg_color(s_pill_link, lv_color_hex(COL_SAGE), 0);
    } else {
        lv_label_set_text(s_lbl_link, "SEARCH");
        lv_obj_set_style_bg_color(s_pill_link, lv_color_hex(COL_AMBER), 0);
    }

    const bool game_active = has_tel && ((tel.status_flags & TEL_FLAG_GAME_TEL_ACTIVE) != 0U);
    if (game_active) {
        lv_obj_add_flag(s_cont_levers, LV_OBJ_FLAG_HIDDEN);
        lv_obj_clear_flag(s_cont_tel, LV_OBJ_FLAG_HIDDEN);

        if (tel.speed_x10 >= 1000U) {
            snprintf(buf, sizeof(buf), "%u", (unsigned)(tel.speed_x10 / 10U));
        } else {
            snprintf(buf, sizeof(buf), "%u.%u",
                     (unsigned)(tel.speed_x10 / 10U),
                     (unsigned)(tel.speed_x10 % 10U));
        }
        lv_label_set_text(s_lbl_speed, buf);

        if (tel.gear < 0)       snprintf(buf, sizeof(buf), "R");
        else if (tel.gear == 0) snprintf(buf, sizeof(buf), "N");
        else                    snprintf(buf, sizeof(buf), "%d", (int)tel.gear);
        lv_label_set_text(s_lbl_gear, buf);

        snprintf(buf, sizeof(buf), "RPM: %u", (unsigned)tel.rpm);
        lv_label_set_text(s_lbl_rpm, buf);
        uint16_t rpm_c = (tel.rpm > 2500U) ? 2500U : tel.rpm;
        lv_bar_set_value(s_bar_rpm, rpm_c, LV_ANIM_OFF);

        snprintf(buf, sizeof(buf), "TEMP: %d C", (int)tel.temp_c);
        lv_label_set_text(s_lbl_temp, buf);

        snprintf(buf, sizeof(buf), "FUEL: %u%%", (unsigned)tel.fuel_pct);
        lv_label_set_text(s_lbl_fuel, buf);
        lv_bar_set_value(s_bar_fuel, (tel.fuel_pct > 100U) ? 100U : tel.fuel_pct, LV_ANIM_OFF);
    } else {
        lv_obj_add_flag(s_cont_tel, LV_OBJ_FLAG_HIDDEN);
        lv_obj_clear_flag(s_cont_levers, LV_OBJ_FLAG_HIDDEN);

        for (uint8_t i = 0; i < 3; ++i) {
            uint8_t pct = has_tel ? tel.lever_pct[i] : 50U;
            if (pct > 100U) pct = 100U;
            snprintf(buf, sizeof(buf), "%u%%", (unsigned)pct);
            lv_label_set_text(s_lbl_levers[i], buf);
            lv_bar_set_value(s_bar_levers[i], pct, LV_ANIM_OFF);
        }
    }
}

}  // namespace

void setup() {
    Serial.begin(115200);
    CockpitNvs::load_unit_config(UNIT_ID_DISPLAY, s_cfg);
    s_active_profile = (s_cfg.active_profile < VEHICLE_PROFILE_COUNT)
                           ? s_cfg.active_profile
                           : (uint8_t)VEHICLE_EXCAVATOR;

    init_waveshare_7in_ch422g();
    s_gfx.init();
    s_gfx.setRotation(0);
    s_gfx.setSwapBytes(false);

    lv_init();
    const size_t buf_pixels = 800U * 40U;
    s_disp_buf = (lv_color_t*)heap_caps_malloc(buf_pixels * sizeof(lv_color_t), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!s_disp_buf) {
        s_disp_buf = (lv_color_t*)malloc(buf_pixels * sizeof(lv_color_t));
    }
    lv_disp_draw_buf_init(&s_draw_buf, s_disp_buf, nullptr, buf_pixels);

    static lv_disp_drv_t disp_drv;
    lv_disp_drv_init(&disp_drv);
    disp_drv.hor_res  = 800;
    disp_drv.ver_res  = 480;
    disp_drv.flush_cb = my_disp_flush;
    disp_drv.draw_buf = &s_draw_buf;
    lv_disp_drv_register(&disp_drv);

    static lv_indev_drv_t indev_drv;
    lv_indev_drv_init(&indev_drv);
    indev_drv.type    = LV_INDEV_TYPE_POINTER;
    indev_drv.read_cb = my_touchpad_read;
    lv_indev_drv_register(&indev_drv);

    build_cab_ui();

    WiFi.mode(WIFI_STA);
    WiFi.disconnect(false, true);
    esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);
    if (esp_now_init() == ESP_OK) {
        esp_now_register_recv_cb(on_display_espnow_recv);
        ensure_espnow_peer(kBroadcastMac);
        if (s_cfg.has_dongle_mac) {
            ensure_espnow_peer(s_cfg.dongle_mac);
        }
    }
}

void loop() {
    const uint32_t now_ms = millis();

    if (s_pairing_active && (int32_t)(now_ms - s_pairing_until_ms) >= 0) {
        s_pairing_active = false;
    }

    lv_timer_handler();

    if ((uint32_t)(now_ms - s_last_ui_ms) >= 50U) {
        s_last_ui_ms = now_ms;
        update_telemetry_ui(now_ms);
    }

    const bool burst = ((int32_t)(s_profile_burst_until - now_ms) > 0);
    const uint32_t tx_period = burst ? 20U : 50U;
    if (s_tx_dirty || (uint32_t)(now_ms - s_last_tx_ms) >= tx_period) {
        s_tx_dirty   = false;
        s_last_tx_ms = now_ms;
        send_display_packet(now_ms);
    }

    delay(4);
}
