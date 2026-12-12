#include "input_logic.h"

#include <string.h>

uint32_t apply_pinky_shift(uint8_t grip_raw_mask, uint8_t pinky_bit_index, uint8_t num_action_bits) {
    if (num_action_bits > 15) {
        num_action_bits = 15;
    }
    const bool pinky_held = (pinky_bit_index < 8) && (((grip_raw_mask >> pinky_bit_index) & 0x01U) != 0U);
    const uint32_t action_mask = (uint32_t)grip_raw_mask & ((1UL << num_action_bits) - 1UL);
    if (pinky_held) {
        return action_mask << num_action_bits;
    }
    return action_mask;
}

uint8_t battery_mv_to_pct(uint16_t mv) {
    struct Point { uint16_t mv; uint8_t pct; };
    static const Point kCurve[] = {
        {4200, 100},
        {4050,  85},
        {3850,  60},
        {3700,  35},
        {3550,  15},
        {3300,   5},
        {3000,   0}
    };
    if (mv >= kCurve[0].mv) return 100;
    const size_t n = sizeof(kCurve) / sizeof(kCurve[0]);
    if (mv <= kCurve[n - 1].mv) return 0;

    for (size_t i = 0; i + 1 < n; ++i) {
        if (mv <= kCurve[i].mv && mv >= kCurve[i + 1].mv) {
            const uint32_t dv   = (uint32_t)(kCurve[i].mv - kCurve[i + 1].mv);
            const uint32_t dpct = (uint32_t)(kCurve[i].pct - kCurve[i + 1].pct);
            const uint32_t frac = (uint32_t)(mv - kCurve[i + 1].mv);
            return (uint8_t)(kCurve[i + 1].pct + (frac * dpct + dv / 2U) / dv);
        }
    }
    return 0;
}

bool is_usb_rail_mv(uint16_t rail_mv) {
    return rail_mv >= 4350U;
}

PulseToggleEngine::PulseToggleEngine(uint32_t pulse_ms, uint32_t debounce_ms)
    : pulse_enable_mask_(0),
      pulse_ms_(pulse_ms),
      debounce_ms_(debounce_ms),
      initialized_(false),
      last_raw_state_(0),
      debounced_state_(0) {
    memset(last_change_ms_, 0, sizeof(last_change_ms_));
    memset(pulse_active_, 0, sizeof(pulse_active_));
    memset(pulse_end_ms_, 0, sizeof(pulse_end_ms_));
}

void PulseToggleEngine::reset(uint16_t initial_switches) {
    initialized_     = true;
    last_raw_state_  = initial_switches;
    debounced_state_ = initial_switches;
    memset(last_change_ms_, 0, sizeof(last_change_ms_));
    memset(pulse_active_, 0, sizeof(pulse_active_));
    memset(pulse_end_ms_, 0, sizeof(pulse_end_ms_));
}

void PulseToggleEngine::set_pulse_mask(uint16_t mask) {
    pulse_enable_mask_ = mask;
}

uint16_t PulseToggleEngine::update(uint16_t raw_switches, uint32_t now_ms) {
    if (!initialized_) {
        // Seed initial physical switch state on boot so pre-latched toggles don't fire spurious pulses.
        reset(raw_switches);
        return (uint16_t)(debounced_state_ & ~pulse_enable_mask_);
    }

    uint16_t out = 0;
    for (uint8_t i = 0; i < MAX_SWITCHES; ++i) {
        const uint16_t bit = (uint16_t)(1U << i);
        const bool raw_on  = (raw_switches & bit) != 0U;
        const bool prev_raw = (last_raw_state_ & bit) != 0U;

        if (raw_on != prev_raw) {
            if (raw_on) {
                last_raw_state_ |= bit;
            } else {
                last_raw_state_ &= (uint16_t)~bit;
            }
            last_change_ms_[i] = now_ms;
        }

        const bool deb_on = (debounced_state_ & bit) != 0U;
        if (raw_on != deb_on && (uint32_t)(now_ms - last_change_ms_[i]) >= debounce_ms_) {
            if (raw_on) {
                debounced_state_ |= bit;
            } else {
                debounced_state_ &= (uint16_t)~bit;
            }
            if ((pulse_enable_mask_ & bit) != 0U) {
                pulse_active_[i]  = true;
                pulse_end_ms_[i]  = now_ms + pulse_ms_;
            }
        }

        if ((pulse_enable_mask_ & bit) != 0U) {
            if (pulse_active_[i]) {
                if ((int32_t)(pulse_end_ms_[i] - now_ms) > 0) {
                    out |= bit;
                } else {
                    pulse_active_[i] = false;
                }
            }
        } else {
            if ((debounced_state_ & bit) != 0U) {
                out |= bit;
            }
        }
    }

    return out;
}

DongleWatchdog::DongleWatchdog(uint32_t timeout_ms)
    : timeout_ms_(timeout_ms) {
    reset();
}

void DongleWatchdog::reset() {
    memset(units_, 0, sizeof(units_));
    memset(&dummy_, 0, sizeof(dummy_));
}

void DongleWatchdog::on_packet(const CockpitPacket_t& pkt, uint32_t now_ms) {
    if (pkt.unit_id < UNIT_ID_LEFT || pkt.unit_id > UNIT_ID_DISPLAY) {
        return;
    }
    DongleUnitState_t& u = units_[pkt.unit_id - 1];
    u.online     = true;
    u.dirty      = true;
    u.last_rx_ms = now_ms;
    u.rx_count++;
    u.last_seq   = pkt.seq;
    for (int i = 0; i < 4; ++i) {
        u.axes[i] = pkt.axes[i];
    }
    u.buttons  = pkt.buttons;
    u.batt_mv  = pkt.batt_mv;
    u.batt_pct = pkt.batt_pct;
    u.flags    = pkt.flags;
}

uint8_t DongleWatchdog::tick(uint32_t now_ms) {
    uint8_t timed_out_mask = 0;
    for (uint8_t idx = 0; idx < NUM_UNITS; ++idx) {
        DongleUnitState_t& u = units_[idx];
        if (u.online && (uint32_t)(now_ms - u.last_rx_ms) > timeout_ms_) {
            u.online = false;
            u.dirty  = true;
            u.timeout_count++;
            for (int i = 0; i < 4; ++i) {
                u.axes[i] = 0;
            }
            u.buttons = 0;
            timed_out_mask |= (uint8_t)(1U << idx);
        }
    }
    return timed_out_mask;
}

const DongleUnitState_t& DongleWatchdog::unit(uint8_t unit_id) const {
    if (unit_id < UNIT_ID_LEFT || unit_id > UNIT_ID_DISPLAY) {
        return dummy_;
    }
    return units_[unit_id - 1];
}

bool DongleWatchdog::consume_dirty(uint8_t unit_id) {
    if (unit_id < UNIT_ID_LEFT || unit_id > UNIT_ID_DISPLAY) {
        return false;
    }
    DongleUnitState_t& u = units_[unit_id - 1];
    if (!u.dirty) {
        return false;
    }
    u.dirty = false;
    return true;
}

BootWebTrigger_t detect_boot_web_trigger(uint8_t unit_id,
                                         bool config_btn_pressed,
                                         bool pcf_present,
                                         uint8_t pcf_active_low_bits) {
    if (config_btn_pressed) {
        return BOOT_WEB_CONFIG_BTN;
    }
    if (!pcf_present) {
        return BOOT_WEB_NONE;
    }
    if (unit_id == UNIT_ID_CONSOLE) {
        if ((pcf_active_low_bits & (1U << 1)) != 0U) {
            return BOOT_WEB_CONSOLE_START_HOLD;
        }
        return BOOT_WEB_NONE;
    }
    if ((pcf_active_low_bits & 0x18U) == 0x18U) {
        return BOOT_WEB_STICK_COMBO_HOLD;
    }
    return BOOT_WEB_NONE;
}

const char* boot_web_trigger_label(BootWebTrigger_t trigger) {
    switch (trigger) {
        case BOOT_WEB_CONFIG_BTN:         return "Config/OTA Button Hold";
        case BOOT_WEB_CONSOLE_START_HOLD: return "Console Start Button Hold";
        case BOOT_WEB_STICK_COMBO_HOLD:   return "Index Trigger + Pinky Shift Hold";
        case BOOT_WEB_NONE:
        default:                          return "Normal Boot";
    }
}

uint8_t mt6701_calc_crc6(uint32_t data18) {
    // MT6701 6-bit CRC: polynomial x^6 + x + 1 (0x43), MSB first over 18 bits
    uint8_t crc = 0;
    for (int i = 17; i >= 0; --i) {
        const uint8_t bit = (uint8_t)((data18 >> i) & 0x01U);
        const uint8_t inv = (uint8_t)(bit ^ ((crc >> 5) & 0x01U));
        crc = (uint8_t)((crc << 1) & 0x3FU);
        if (inv) {
            crc ^= 0x03U;
        }
    }
    return crc;
}

uint32_t mt6701_encode_frame(uint16_t angle14, uint8_t status4) {
    const uint32_t data18 = (((uint32_t)(angle14 & 0x3FFFU)) << 4) | (uint32_t)(status4 & 0x0FU);
    const uint8_t  crc6   = mt6701_calc_crc6(data18);
    return (data18 << 6) | (uint32_t)(crc6 & 0x3FU);
}

Mt6701Decoded_t mt6701_decode_frame(uint32_t frame24) {
    Mt6701Decoded_t res = {0, 0, 0, false, true, "Sensor Offline"};
    const uint32_t frame = frame24 & 0xFFFFFFUL;
    if (frame == 0xFFFFFFUL) {
        res.status_text = "Not Connected";
        return res;
    }

    const uint32_t data18 = (frame >> 6) & 0x3FFFFUL;
    const uint8_t  rx_crc = (uint8_t)(frame & 0x3FU);
    if (mt6701_calc_crc6(data18) != rx_crc) {
        res.status_text = "SPI CRC Error";
        return res;
    }

    const uint16_t angle14 = (uint16_t)((frame >> 10) & 0x3FFFU);
    const uint8_t  mg      = (uint8_t)((frame >> 6) & 0x0FU);
    const bool     loss    = (mg & 0x08U) != 0U;
    const bool     mag_hi  = (mg & 0x02U) != 0U;
    const bool     mag_lo  = (mg & 0x01U) != 0U;

    res.angle14    = angle14;
    res.mag_status = mg;
    res.ok         = true;

    if (loss) {
        res.mag_warn         = true;
        res.field_health_pct = 0;
        res.status_text      = "No Magnet Detected";
    } else if (mag_lo) {
        res.mag_warn         = true;
        res.field_health_pct = 35;
        res.status_text      = "Field Weak (Reduce Air Gap)";
    } else if (mag_hi) {
        res.mag_warn         = true;
        res.field_health_pct = 55;
        res.status_text      = "Field Strong (Increase Air Gap)";
    } else {
        res.mag_warn         = false;
        res.field_health_pct = 100;
        res.status_text      = "Optimal (1.2 mm Nominal)";
    }

    return res;
}

HubPairingFilter::HubPairingFilter(bool accept_console_wireless)
    : accept_console_wireless_(accept_console_wireless) {
    reset();
}

void HubPairingFilter::reset() {
    pairing_active_         = false;
    pairing_until_ms_       = 0;
    rejected_foreign_count_ = 0;
    clear_all();
}

void HubPairingFilter::clear_all() {
    memset(has_unit_, 0, sizeof(has_unit_));
    memset(unit_mac_, 0, sizeof(unit_mac_));
}

void HubPairingFilter::load_slot(uint8_t unit_id, bool has_mac, const uint8_t mac[6]) {
    if (unit_id < UNIT_ID_LEFT || unit_id > UNIT_ID_DISPLAY) {
        return;
    }
    const uint8_t idx = (uint8_t)(unit_id - 1U);
    has_unit_[idx] = has_mac && (mac != nullptr);
    if (has_unit_[idx]) {
        memcpy(unit_mac_[idx], mac, 6);
    } else {
        memset(unit_mac_[idx], 0, 6);
    }
}

void HubPairingFilter::start_pairing(uint32_t now_ms, uint32_t duration_ms) {
    pairing_active_   = true;
    pairing_until_ms_ = now_ms + duration_ms;
}

void HubPairingFilter::stop_pairing() {
    pairing_active_ = false;
}

void HubPairingFilter::tick(uint32_t now_ms) {
    if (pairing_active_ && (int32_t)(now_ms - pairing_until_ms_) >= 0) {
        pairing_active_ = false;
    }
}

uint32_t HubPairingFilter::pairing_remaining_ms(uint32_t now_ms) const {
    if (!pairing_active_) {
        return 0;
    }
    const int32_t rem = (int32_t)(pairing_until_ms_ - now_ms);
    return (rem > 0) ? (uint32_t)rem : 0U;
}

bool HubPairingFilter::has_unit(uint8_t unit_id) const {
    if (unit_id < UNIT_ID_LEFT || unit_id > UNIT_ID_DISPLAY) {
        return false;
    }
    return has_unit_[unit_id - 1U];
}

bool HubPairingFilter::get_unit_mac(uint8_t unit_id, uint8_t out_mac[6]) const {
    if (!out_mac || !has_unit(unit_id)) {
        return false;
    }
    memcpy(out_mac, unit_mac_[unit_id - 1U], 6);
    return true;
}

HubPairingResult_t HubPairingFilter::evaluate_rx(uint8_t unit_id,
                                                 uint8_t flags,
                                                 const uint8_t src_mac[6],
                                                 uint32_t now_ms) {
    HubPairingResult_t res = {false, false, false, false};
    tick(now_ms);

    if (!src_mac || unit_id < UNIT_ID_LEFT || unit_id > UNIT_ID_DISPLAY) {
        return res;
    }
    if (!accept_console_wireless_ && unit_id == UNIT_ID_CONSOLE) {
        return res;
    }

    const uint8_t idx         = (uint8_t)(unit_id - 1U);
    const bool    is_pair_pkt = (flags & PKT_FLAG_PAIRING) != 0U;

    if (pairing_active_ && is_pair_pkt) {
        if (!has_unit_[idx] || memcmp(unit_mac_[idx], src_mac, 6) != 0) {
            memcpy(unit_mac_[idx], src_mac, 6);
            has_unit_[idx]   = true;
            res.newly_paired = true;
        }
        res.send_pair_ack = true;
    }

    const bool allowed = !has_unit_[idx] || (memcmp(unit_mac_[idx], src_mac, 6) == 0);
    if (!allowed) {
        rejected_foreign_count_++;
        res.rejected_foreign = true;
        return res;
    }

    res.accepted = true;
    return res;
}

UnitPairingFilter::UnitPairingFilter() {
    reset(false, nullptr);
}

void UnitPairingFilter::reset(bool has_dongle, const uint8_t mac[6]) {
    pairing_active_         = false;
    pairing_until_ms_       = 0;
    rejected_foreign_count_ = 0;
    has_dongle_mac_         = has_dongle && (mac != nullptr);
    if (has_dongle_mac_) {
        memcpy(dongle_mac_, mac, 6);
    } else {
        memset(dongle_mac_, 0, 6);
    }
}

void UnitPairingFilter::start_pairing(uint32_t now_ms, uint32_t duration_ms) {
    pairing_active_   = true;
    pairing_until_ms_ = now_ms + duration_ms;
}

void UnitPairingFilter::stop_pairing() {
    pairing_active_ = false;
}

void UnitPairingFilter::tick(uint32_t now_ms) {
    if (pairing_active_ && (int32_t)(now_ms - pairing_until_ms_) >= 0) {
        pairing_active_ = false;
    }
}

bool UnitPairingFilter::get_dongle_mac(uint8_t out_mac[6]) const {
    if (!out_mac || !has_dongle_mac_) {
        return false;
    }
    memcpy(out_mac, dongle_mac_, 6);
    return true;
}

UnitPairingResult_t UnitPairingFilter::evaluate_rx(uint8_t my_unit_id,
                                                   uint8_t pkt_unit_id,
                                                   uint8_t pkt_flags,
                                                   const uint8_t src_mac[6],
                                                   uint32_t now_ms) {
    UnitPairingResult_t res = {false, false, false};
    tick(now_ms);

    if (!src_mac || pkt_unit_id != my_unit_id) {
        return res;
    }

    if (pairing_active_ && (pkt_flags & PKT_FLAG_PAIRING) != 0U) {
        memcpy(dongle_mac_, src_mac, 6);
        has_dongle_mac_  = true;
        pairing_active_  = false;
        res.newly_paired = true;
    }

    if ((pkt_flags & PKT_FLAG_PROFILE_CMD) != 0U) {
        const bool allowed = !has_dongle_mac_ || (memcmp(dongle_mac_, src_mac, 6) == 0);
        if (allowed) {
            res.accept_profile_cmd = true;
        } else {
            rejected_foreign_count_++;
            res.rejected_foreign = true;
        }
    }

    return res;
}
