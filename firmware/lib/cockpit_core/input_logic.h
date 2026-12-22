#pragma once

#include <stdint.h>
#include "cockpit_protocol.h"

// Maps 4 grip action buttons (bits 0..3) to bits 0..3 (unshifted) or bits 4..7 (when pinky shift bit 4 is held).
uint32_t apply_pinky_shift(uint8_t grip_raw_mask, uint8_t pinky_bit_index = 4, uint8_t num_action_bits = 4);

// Converts Li-Ion battery voltage (mV) to state-of-charge percentage [0..100].
uint8_t battery_mv_to_pct(uint16_t mv);

// Returns true when measured VBUS/rail voltage indicates external 5V USB power (>= 4350 mV).
bool is_usb_rail_mv(uint16_t rail_mv);

// Stateful debounce + configurable 50 ms momentary Pulse-on-Toggle engine for up to 16 switches.
class PulseToggleEngine {
public:
    static constexpr uint8_t  MAX_SWITCHES      = 16;
    static constexpr uint32_t DEFAULT_PULSE_MS  = 50;
    static constexpr uint32_t DEFAULT_DEBOUNCE_MS = 15;

    explicit PulseToggleEngine(uint32_t pulse_ms = DEFAULT_PULSE_MS,
                               uint32_t debounce_ms = DEFAULT_DEBOUNCE_MS);

    void reset(uint16_t initial_switches = 0);
    void set_pulse_mask(uint16_t mask);
    uint16_t pulse_mask() const { return pulse_enable_mask_; }

    void set_pulse_duration_ms(uint32_t ms) { pulse_ms_ = ms; }
    uint32_t pulse_duration_ms() const { return pulse_ms_; }

    // Updates switch debouncing and pulse timers; returns resulting 16-bit logical button mask.
    uint16_t update(uint16_t raw_switches, uint32_t now_ms);

    uint16_t debounced_state() const { return debounced_state_; }

private:
    uint16_t pulse_enable_mask_;
    uint32_t pulse_ms_;
    uint32_t debounce_ms_;
    bool     initialized_;
    uint16_t last_raw_state_;
    uint16_t debounced_state_;
    uint32_t last_change_ms_[MAX_SWITCHES];
    bool     pulse_active_[MAX_SWITCHES];
    uint32_t pulse_end_ms_[MAX_SWITCHES];
};

// Per-unit state and 300 ms stale-packet watchdog for dongle_rx.
struct DongleUnitState_t {
    bool     online;
    bool     dirty;       // true when USB report needs to be pushed
    uint32_t last_rx_ms;
    uint32_t rx_count;
    uint32_t timeout_count;
    uint8_t  last_seq;
    int16_t  axes[4];
    uint32_t buttons;
    uint16_t batt_mv;
    uint8_t  batt_pct;
    uint8_t  flags;
};

class DongleWatchdog {
public:
    static constexpr uint32_t DEFAULT_TIMEOUT_MS = 300;
    static constexpr uint8_t  NUM_UNITS = 4;  // indices 0..3 correspond to unit_id 1..4

    explicit DongleWatchdog(uint32_t timeout_ms = DEFAULT_TIMEOUT_MS);

    void reset();
    void on_packet(const CockpitPacket_t& pkt, uint32_t now_ms);

    // Checks all units for stale packets (> timeout_ms). Returns bitmask of units that timed out on this tick.
    uint8_t tick(uint32_t now_ms);

    const DongleUnitState_t& unit(uint8_t unit_id) const;
    bool consume_dirty(uint8_t unit_id);

    uint32_t timeout_ms() const { return timeout_ms_; }

private:
    uint32_t timeout_ms_;
    DongleUnitState_t units_[NUM_UNITS];
    DongleUnitState_t dummy_;
};

// Boot-hold setup trigger decision helper (shared between ESP32 setup() and native tests).
enum BootWebTrigger_t : uint8_t {
    BOOT_WEB_NONE = 0,
    BOOT_WEB_CONFIG_BTN,
    BOOT_WEB_CONSOLE_START_HOLD,
    BOOT_WEB_STICK_COMBO_HOLD
};

BootWebTrigger_t detect_boot_web_trigger(uint8_t unit_id,
                                         bool config_btn_pressed,
                                         bool pcf_present,
                                         uint8_t pcf_active_low_bits);
const char* boot_web_trigger_label(BootWebTrigger_t trigger);

// Pure 24-bit MT6701 SPI frame decoder & field health evaluator.
struct Mt6701Decoded_t {
    uint16_t    angle14;          // 0..16383
    uint8_t     mag_status;       // 4-bit raw status nibble
    uint8_t     field_health_pct; // 0..100 diagnostic score
    bool        ok;               // CRC-6 valid and sensor responded
    bool        mag_warn;         // true if field weak/strong/lost or SPI fault
    const char* status_text;
};

uint8_t         mt6701_calc_crc6(uint32_t data18);
uint32_t        mt6701_encode_frame(uint16_t angle14, uint8_t status4);
Mt6701Decoded_t mt6701_decode_frame(uint32_t frame24);

// ESP-NOW 4-unit MAC-locked pairing state machine for Hub/Dongle.
struct HubPairingResult_t {
    bool accepted;
    bool newly_paired;
    bool send_pair_ack;
    bool rejected_foreign;
};

class HubPairingFilter {
public:
    static constexpr uint8_t NUM_SLOTS = 4;

    explicit HubPairingFilter(bool accept_console_wireless = true);

    void reset();
    void load_slot(uint8_t unit_id, bool has_mac, const uint8_t mac[6]);
    void clear_all();

    void start_pairing(uint32_t now_ms, uint32_t duration_ms = 60000U);
    void stop_pairing();
    void tick(uint32_t now_ms);

    bool     is_pairing() const { return pairing_active_; }
    uint32_t pairing_remaining_ms(uint32_t now_ms) const;
    bool     has_unit(uint8_t unit_id) const;
    bool     get_unit_mac(uint8_t unit_id, uint8_t out_mac[6]) const;
    uint32_t rejected_foreign_count() const { return rejected_foreign_count_; }

    HubPairingResult_t evaluate_rx(uint8_t unit_id,
                                   uint8_t flags,
                                   const uint8_t src_mac[6],
                                   uint32_t now_ms);

private:
    bool     accept_console_wireless_;
    bool     pairing_active_;
    uint32_t pairing_until_ms_;
    bool     has_unit_[NUM_SLOTS];
    uint8_t  unit_mac_[NUM_SLOTS][6];
    uint32_t rejected_foreign_count_;
};

// ESP-NOW MAC-locked pairing state machine for Left/Right sticks & Display.
struct UnitPairingResult_t {
    bool accept_profile_cmd;
    bool newly_paired;
    bool rejected_foreign;
};

class UnitPairingFilter {
public:
    UnitPairingFilter();

    void reset(bool has_dongle = false, const uint8_t mac[6] = nullptr);
    void start_pairing(uint32_t now_ms, uint32_t duration_ms = 60000U);
    void stop_pairing();
    void tick(uint32_t now_ms);

    bool     is_pairing() const { return pairing_active_; }
    bool     has_dongle_mac() const { return has_dongle_mac_; }
    bool     get_dongle_mac(uint8_t out_mac[6]) const;
    uint32_t rejected_foreign_count() const { return rejected_foreign_count_; }

    UnitPairingResult_t evaluate_rx(uint8_t my_unit_id,
                                    uint8_t pkt_unit_id,
                                    uint8_t pkt_flags,
                                    const uint8_t src_mac[6],
                                    uint32_t now_ms);

private:
    bool     pairing_active_;
    uint32_t pairing_until_ms_;
    bool     has_dongle_mac_;
    uint8_t  dongle_mac_[6];
    uint32_t rejected_foreign_count_;
};
