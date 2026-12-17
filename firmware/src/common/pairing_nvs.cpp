#include "pairing_nvs.h"

#include <Preferences.h>
#include <stdio.h>
#include <string.h>

static constexpr uint32_t UNIT_CFG_MAGIC = 0x48534302UL;
static const char* kNvsNamespaceDongle = "hs_dongle";
static const char* kNvsNamespaceUnit   = "hs_unit";

static bool is_valid_unicast_mac(const uint8_t mac[6]) {
    if (!mac) return false;
    bool all_zero = true;
    bool all_ff   = true;
    for (int i = 0; i < 6; ++i) {
        if (mac[i] != 0x00U) all_zero = false;
        if (mac[i] != 0xFFU) all_ff   = false;
    }
    return !all_zero && !all_ff && ((mac[0] & 0x01U) == 0U);
}

static void sanitize_unit_config(uint8_t unit_id, UnitConfig_t& cfg) {
    if (cfg.active_profile >= VEHICLE_PROFILE_COUNT) {
        cfg.active_profile = VEHICLE_EXCAVATOR;
    }
    if ((uint8_t)cfg.preset > (uint8_t)PRESET_ENGCON) {
        cfg.preset = PRESET_ISO;
    }
    if (cfg.transport_mode > TRANSPORT_BLE) {
        cfg.transport_mode = TRANSPORT_AUTO;
    }
    if (cfg.pulse_duration_ms < 20U) {
        cfg.pulse_duration_ms = 20U;
    } else if (cfg.pulse_duration_ms > 250U) {
        cfg.pulse_duration_ms = 250U;
    }
    if (cfg.sleep_timeout_min > 120U) {
        cfg.sleep_timeout_min = 120U;
    }
    if (cfg.has_dongle_mac && !is_valid_unicast_mac(cfg.dongle_mac)) {
        cfg.has_dongle_mac = false;
        memset(cfg.dongle_mac, 0, sizeof(cfg.dongle_mac));
    }

    cfg.wifi_ssid[sizeof(cfg.wifi_ssid) - 1] = '\0';
    cfg.wifi_pass[sizeof(cfg.wifi_pass) - 1] = '\0';

    for (uint8_t p = 0; p < VEHICLE_PROFILE_COUNT; ++p) {
        for (uint8_t i = 0; i < 4; ++i) {
            if (cfg.profiles[p].deadzone_pct[i] > 25U) {
                cfg.profiles[p].deadzone_pct[i] = 25U;
            }
            if (cfg.profiles[p].expo_pct[i] > 100U) {
                cfg.profiles[p].expo_pct[i] = 100U;
            }
        }
    }

    AxisConfig_t defaults[4];
    init_default_axis_configs(unit_id, defaults);
    for (uint8_t i = 0; i < 4; ++i) {
        if (cfg.axis_map[i] >= 4U) {
            cfg.axis_map[i] = i;
        }
        cfg.axes[i].is_centered    = defaults[i].is_centered;
        cfg.axes[i].is_14bit_angle = defaults[i].is_14bit_angle;
        if (cfg.axes[i].raw_min == cfg.axes[i].raw_max) {
            cfg.axes[i].raw_min    = defaults[i].raw_min;
            cfg.axes[i].raw_center = defaults[i].raw_center;
            cfg.axes[i].raw_max    = defaults[i].raw_max;
        }
    }
}

namespace CockpitNvs {

void load_dongle_pairing(DonglePairingConfig_t& out) {
    memset(&out, 0, sizeof(out));
    Preferences prefs;
    if (!prefs.begin(kNvsNamespaceDongle, true)) {
        return;
    }
    const char* keys[4] = {"mac1", "mac2", "mac3", "mac4"};
    for (int i = 0; i < 4; ++i) {
        if (prefs.getBytesLength(keys[i]) == 6) {
            uint8_t tmp[6] = {};
            prefs.getBytes(keys[i], tmp, 6);
            if (is_valid_unicast_mac(tmp)) {
                memcpy(out.unit_mac[i], tmp, 6);
                out.has_unit[i] = true;
            }
        }
    }
    prefs.end();
}

void save_dongle_unit_mac(uint8_t unit_id, const uint8_t mac[6]) {
    if (unit_id < 1 || unit_id > 4 || !is_valid_unicast_mac(mac)) return;
    Preferences prefs;
    if (!prefs.begin(kNvsNamespaceDongle, false)) {
        return;
    }
    const char* keys[4] = {"mac1", "mac2", "mac3", "mac4"};
    prefs.putBytes(keys[unit_id - 1], mac, 6);
    prefs.end();
}

void clear_dongle_pairing() {
    Preferences prefs;
    if (!prefs.begin(kNvsNamespaceDongle, false)) {
        return;
    }
    prefs.clear();
    prefs.end();
}

void init_default_unit_config(uint8_t unit_id, UnitConfig_t& cfg) {
    memset(&cfg, 0, sizeof(cfg));
    cfg.magic = UNIT_CFG_MAGIC;
    cfg.has_dongle_mac = false;
    init_default_axis_configs(unit_id, cfg.axes);
    cfg.preset = PRESET_ISO;
    apply_control_preset(unit_id, cfg.preset, cfg.axes, cfg.axis_map);
    cfg.active_profile = VEHICLE_EXCAVATOR;
    init_default_vehicle_profiles(unit_id, cfg.profiles);
    apply_vehicle_profile(cfg.axes, cfg.profiles[cfg.active_profile]);
    // Default console toggle switches (bits 0..7) to Pulse-on-Toggle enabled for Dirt Town / FarmSim
    cfg.pulse_mask        = (unit_id == 3) ? 0x00FFU : 0x0000U;
    cfg.pulse_duration_ms = 50U;
    cfg.sleep_timeout_min = 15U;
    cfg.transport_mode    = TRANSPORT_AUTO;
    cfg.dark_mode         = false;
}

void load_unit_config(uint8_t unit_id, UnitConfig_t& cfg) {
    init_default_unit_config(unit_id, cfg);
    Preferences prefs;
    if (!prefs.begin(kNvsNamespaceUnit, true)) {
        return;
    }
    if (prefs.getBytesLength("cfg") == sizeof(UnitConfig_t)) {
        UnitConfig_t loaded;
        prefs.getBytes("cfg", &loaded, sizeof(UnitConfig_t));
        if (loaded.magic == UNIT_CFG_MAGIC) {
            cfg = loaded;
        }
    }
    prefs.end();
    sanitize_unit_config(unit_id, cfg);
    apply_vehicle_profile(cfg.axes, cfg.profiles[cfg.active_profile]);
}

bool save_unit_config(const UnitConfig_t& cfg) {
    Preferences prefs;
    if (!prefs.begin(kNvsNamespaceUnit, false)) {
        return false;
    }
    UnitConfig_t to_save = cfg;
    to_save.magic = UNIT_CFG_MAGIC;
    if (to_save.active_profile >= VEHICLE_PROFILE_COUNT) {
        to_save.active_profile = VEHICLE_EXCAVATOR;
    }
    to_save.wifi_ssid[sizeof(to_save.wifi_ssid) - 1] = '\0';
    to_save.wifi_pass[sizeof(to_save.wifi_pass) - 1] = '\0';
    for (uint8_t p = 0; p < VEHICLE_PROFILE_COUNT; ++p) {
        for (uint8_t i = 0; i < 4; ++i) {
            if (to_save.profiles[p].deadzone_pct[i] > 25U) {
                to_save.profiles[p].deadzone_pct[i] = 25U;
            }
            if (to_save.profiles[p].expo_pct[i] > 100U) {
                to_save.profiles[p].expo_pct[i] = 100U;
            }
        }
    }
    size_t written = prefs.putBytes("cfg", &to_save, sizeof(UnitConfig_t));
    prefs.end();
    return written == sizeof(UnitConfig_t);
}

void format_mac(const uint8_t mac[6], char* out, size_t out_len) {
    if (!out || out_len < 18) return;
    snprintf(out, out_len, "%02X:%02X:%02X:%02X:%02X:%02X",
             mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}

bool parse_mac(const char* str, uint8_t out_mac[6]) {
    if (!str || !out_mac) return false;
    unsigned int b[6] = {0};
    if (sscanf(str, "%2x:%2x:%2x:%2x:%2x:%2x",
               &b[0], &b[1], &b[2], &b[3], &b[4], &b[5]) != 6) {
        return false;
    }
    for (int i = 0; i < 6; ++i) {
        out_mac[i] = (uint8_t)b[i];
    }
    return true;
}

}  // namespace CockpitNvs
