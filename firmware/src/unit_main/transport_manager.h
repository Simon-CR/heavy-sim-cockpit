#pragma once

#include <stdint.h>
#include "cockpit_protocol.h"
#include "common/pairing_nvs.h"

enum ActiveTransport_t : uint8_t {
    ACTIVE_TX_NONE = 0,
    ACTIVE_TX_ESPNOW,
    ACTIVE_TX_USB,
    ACTIVE_TX_BLE
};

struct PairingSlotDiag_t {
    uint8_t  unit_id;
    bool     paired;
    uint8_t  mac[6];
    bool     online;
    uint32_t rx_count;
    uint32_t timeout_count;
    uint16_t batt_mv;
    uint8_t  batt_pct;
    bool     mag_warn;
    uint32_t last_rx_age_ms;
};

struct PairingDiagnostics_t {
    bool              is_hub;
    bool              pairing_active;
    uint32_t          pairing_remaining_ms;
    uint32_t          rejected_foreign_count;
    bool              has_dongle_mac;
    uint8_t           dongle_mac[6];
    PairingSlotDiag_t slots[4];
};

class TransportManager {
public:
    TransportManager() = default;

    void begin(uint8_t unit_id, UnitConfig_t* cfg);
    void send_state(const int16_t axes[4], uint32_t buttons, uint16_t batt_mv,
                    uint8_t batt_pct, bool mag_warn, bool active_motion, uint32_t now_ms);

    void trigger_pairing(uint32_t duration_ms = 60000U);
    void clear_pairing();
    void get_pairing_diagnostics(PairingDiagnostics_t& out, uint32_t now_ms) const;
    void broadcast_profile(uint8_t profile_id);
    int8_t consume_pending_profile();
    bool get_latest_telemetry(CockpitTelemetryPacket_t& out);
    uint32_t get_virtual_buttons() const;
    bool has_any_unit_online() const;
    bool has_any_mag_warn() const;

    bool is_pairing() const;
    bool is_usb_mounted() const;
    bool is_ble_connected() const;
    ActiveTransport_t active_transport() const { return active_tx_; }
    const char* active_transport_name() const;

    // Called by Web Configurator if STA/AP Wi-Fi starts/stops
    void on_wifi_mode_changed();

private:
    uint8_t           unit_id_                = UNIT_ID_LEFT;
    UnitConfig_t*     cfg_                    = nullptr;
    uint8_t           seq_                    = 0;
    uint32_t          last_tx_ms_             = 0;
    bool              espnow_ready_           = false;
    bool              usb_ready_              = false;
    bool              ble_started_            = false;
    bool              pairing_active_         = false;
    uint32_t          pairing_until_ms_       = 0;
    bool              profile_burst_active_   = false;
    uint8_t           profile_burst_id_       = 0;
    uint32_t          profile_burst_until_ms_ = 0;
    uint32_t          last_profile_espnow_ms_ = 0;
    ActiveTransport_t active_tx_              = ACTIVE_TX_NONE;

    void init_usb_hid();
    void init_espnow();
    void init_ble_hid();
    void send_usb_hid(const int16_t axes[4], uint32_t buttons);
    void send_ble_hid(const int16_t axes[4], uint32_t buttons, uint8_t batt_pct);
    void send_espnow(const int16_t axes[4], uint32_t buttons, uint16_t batt_mv,
                     uint8_t batt_pct, bool mag_warn, bool usb_pwr);
};
