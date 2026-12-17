#pragma once

#include <stdint.h>
#include <stddef.h>
#include "axis_shaping.h"

enum TransportMode_t : uint8_t {
    TRANSPORT_AUTO   = 0,  // Wired USB-C HID when enumerated on PC, else ESP-NOW
    TRANSPORT_ESPNOW = 1,
    TRANSPORT_USB    = 2,
    TRANSPORT_BLE    = 3
};

struct DonglePairingConfig_t {
    bool    has_unit[4];
    uint8_t unit_mac[4][6];
};

struct UnitConfig_t {
    uint32_t             magic;
    bool                 has_dongle_mac;
    uint8_t              dongle_mac[6];
    AxisConfig_t         axes[4];
    uint8_t              axis_map[4];
    ControlPresetId_t    preset;
    uint8_t              active_profile;
    AxisShapingProfile_t profiles[3];
    uint16_t             pulse_mask;
    uint16_t             pulse_duration_ms;
    uint16_t             sleep_timeout_min;
    uint8_t              transport_mode;
    bool                 dark_mode;
    char                 wifi_ssid[33];
    char                 wifi_pass[65];
};

namespace CockpitNvs {

void load_dongle_pairing(DonglePairingConfig_t& out);
void save_dongle_unit_mac(uint8_t unit_id, const uint8_t mac[6]);
void clear_dongle_pairing();

void init_default_unit_config(uint8_t unit_id, UnitConfig_t& cfg);
void load_unit_config(uint8_t unit_id, UnitConfig_t& cfg);
bool save_unit_config(const UnitConfig_t& cfg);
void format_mac(const uint8_t mac[6], char* out, size_t out_len);
bool parse_mac(const char* str, uint8_t out_mac[6]);

}  // namespace CockpitNvs
