#pragma once

#include <Arduino.h>
#include <stdint.h>
#include "common/pairing_nvs.h"
#include "transport_manager.h"

struct LiveTelemetry_t {
    int32_t     raw_axes[4];
    int16_t     shaped_axes[4];
    uint32_t    buttons;
    uint16_t    batt_mv;
    uint8_t     batt_pct;
    bool        usb_pwr;
    bool        mag_warn[4];
    uint8_t     mag_pct[4];
    const char* mag_text[4];
};

class WebConfigurator {
public:
    WebConfigurator() = default;

    void begin(uint8_t unit_id, UnitConfig_t* cfg, TransportManager* tx_mgr);
    void start(const char* trigger_reason = "Manual Toggle");
    void stop();
    void handle_client(const LiveTelemetry_t& live);

    bool is_active() const { return active_; }
    bool is_calibrating() const { return cal_active_; }
    void feed_calibration(const int32_t raw_axes[4]);

private:
    uint8_t           unit_id_    = 1;
    UnitConfig_t*     cfg_        = nullptr;
    TransportManager* tx_mgr_     = nullptr;
    bool              active_     = false;
    bool              cal_active_ = false;
    int32_t           cal_min_[4] = {};
    int32_t           cal_max_[4] = {};
    int32_t           cal_ctr_[4] = {};
    char              boot_reason_[48] = "Manual Toggle";
    LiveTelemetry_t   last_live_  = {};

    void register_routes();
    const char* axis_label(uint8_t idx) const;
    const char* unit_title() const;
    String build_pairing_json() const;
};
