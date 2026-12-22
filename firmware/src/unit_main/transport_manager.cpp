#include "transport_manager.h"

#include <Arduino.h>
#include <USB.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "input_logic.h"

#ifdef COCKPIT_HUB_BUILD

#include "usb_hub/dongle_usb.h"

namespace {

struct RxQueueItem_t {
    uint8_t         src_mac[6];
    CockpitPacket_t pkt;
};

struct GameTelemetryState_t {
    bool     active;
    uint32_t updated_ms;
    uint16_t speed_x10;
    uint16_t rpm;
    int8_t   gear;
    int16_t  temp_c;
    uint8_t  fuel_pct;
};

static const uint8_t      kBroadcastMac[6]   = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
static constexpr uint32_t kGameTelExpiryMs   = 5000U;
static constexpr uint32_t kTelTxPeriodMs     = 200U;

UnitConfig_t*         s_cfg_ptr          = nullptr;
QueueHandle_t         s_rx_queue         = nullptr;
DongleWatchdog        s_watchdog(300);
DonglePairingConfig_t s_pairing_cfg      = {};
HubPairingFilter      s_pairing_filter(false);
portMUX_TYPE          s_hub_mux          = portMUX_INITIALIZER_UNLOCKED;

volatile bool         s_pairing_mode     = false;
volatile bool         s_pairing_start_req = false;
volatile uint32_t     s_pairing_req_ms   = 60000U;
volatile bool         s_unpair_req       = false;
volatile bool         s_status_req       = false;
volatile int8_t      s_pending_profile  = -1;
volatile int8_t      s_web_relay_prof   = -1;
volatile uint32_t    s_virtual_btns     = 0;
volatile bool        s_any_online       = false;
volatile bool        s_any_mag_warn     = false;

int16_t              s_local_axes[3]    = {};
uint32_t             s_local_btns       = 0;
bool                 s_local_init       = false;
bool                 s_local_dirty      = false;
GameTelemetryState_t s_game_tel         = {};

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

void send_pairing_ack(const uint8_t dest_mac[6], uint8_t unit_id) {
    ensure_espnow_peer(dest_mac);
    CockpitPacket_t ack = {};
    ack.unit_id = unit_id;
    ack.flags   = PKT_FLAG_PAIRING;
    cockpit_packet_finalize(&ack);
    esp_now_send(dest_mac, (const uint8_t*)&ack, sizeof(ack));
}

void send_profile_relay(uint8_t target_unit_id, uint8_t profile_id) {
    if (target_unit_id < UNIT_ID_LEFT || target_unit_id > UNIT_ID_RIGHT) {
        return;
    }
    const uint8_t idx = (uint8_t)(target_unit_id - 1);
    const uint8_t* dest = s_pairing_cfg.has_unit[idx]
                              ? s_pairing_cfg.unit_mac[idx]
                              : kBroadcastMac;
    ensure_espnow_peer(dest);
    CockpitPacket_t cmd = {};
    cmd.unit_id = target_unit_id;
    cmd.flags   = (uint8_t)(PKT_FLAG_PROFILE_CMD | cockpit_flags_pack_profile(profile_id));
    cockpit_packet_finalize(&cmd);
    esp_now_send(dest, (const uint8_t*)&cmd, sizeof(cmd));
}

void send_display_telemetry(uint32_t now_ms, const int16_t local_axes[3]) {
    const DongleUnitState_t& u_left  = s_watchdog.unit(UNIT_ID_LEFT);
    const DongleUnitState_t& u_right = s_watchdog.unit(UNIT_ID_RIGHT);

    uint8_t prof = VEHICLE_EXCAVATOR;
    if (s_cfg_ptr && s_cfg_ptr->active_profile < VEHICLE_PROFILE_COUNT) {
        prof = s_cfg_ptr->active_profile;
    }

    CockpitTelemetryPacket_t tel = {};
    tel.active_profile = prof;
    if (u_left.online) {
        tel.status_flags |= TEL_FLAG_LEFT_ONLINE;
        tel.left_batt_pct = u_left.batt_pct;
        if ((u_left.flags & PKT_FLAG_MAG_WARN) != 0U) {
            tel.status_flags |= TEL_FLAG_LEFT_MAG_WARN;
        }
    }
    if (u_right.online) {
        tel.status_flags |= TEL_FLAG_RIGHT_ONLINE;
        tel.right_batt_pct = u_right.batt_pct;
        if ((u_right.flags & PKT_FLAG_MAG_WARN) != 0U) {
            tel.status_flags |= TEL_FLAG_RIGHT_MAG_WARN;
        }
    }
    for (int i = 0; i < 3; ++i) {
        tel.lever_pct[i] = cockpit_axis_to_pct(local_axes[i]);
    }

    GameTelemetryState_t gt;
    portENTER_CRITICAL(&s_hub_mux);
    gt = s_game_tel;
    portEXIT_CRITICAL(&s_hub_mux);

    if (gt.active && (uint32_t)(now_ms - gt.updated_ms) <= kGameTelExpiryMs) {
        tel.status_flags |= TEL_FLAG_GAME_TEL_ACTIVE;
        tel.speed_x10 = gt.speed_x10;
        tel.rpm       = gt.rpm;
        tel.gear      = gt.gear;
        tel.temp_c    = gt.temp_c;
        tel.fuel_pct  = gt.fuel_pct;
    }

    cockpit_telemetry_finalize(&tel);

    const uint8_t* dest = s_pairing_cfg.has_unit[UNIT_ID_DISPLAY - 1]
                              ? s_pairing_cfg.unit_mac[UNIT_ID_DISPLAY - 1]
                              : kBroadcastMac;
    ensure_espnow_peer(dest);
    esp_now_send(dest, (const uint8_t*)&tel, sizeof(tel));
}

void print_hub_status() {
    uint8_t my_mac[6] = {};
    WiFi.macAddress(my_mac);
    char mac_str[18];
    CockpitNvs::format_mac(my_mac, mac_str, sizeof(mac_str));
    const uint8_t prof = (s_cfg_ptr && s_cfg_ptr->active_profile < VEHICLE_PROFILE_COUNT)
                             ? s_cfg_ptr->active_profile
                             : 0U;
    Serial.printf("[HUB] MAC=%s USB=%s Pairing=%s Mode=%u\n",
                  mac_str,
                  DongleUsb::mounted() ? "MOUNTED" : "WAIT",
                  s_pairing_mode ? "ON" : "OFF",
                  (unsigned)prof);

    static const char* kNames[4] = {"Left Stick", "Right Stick", "Side Console (Local)", "7in Display"};
    for (uint8_t id = UNIT_ID_LEFT; id <= UNIT_ID_DISPLAY; ++id) {
        if (id == UNIT_ID_CONSOLE) {
            Serial.printf("  Unit %u (%s): LOCAL | VirtBtns=0x%03lX\n",
                          id, kNames[id - 1], (unsigned long)s_virtual_btns);
            continue;
        }
        const DongleUnitState_t& u = s_watchdog.unit(id);
        char pmac[18] = "UNPAIRED";
        if (s_pairing_cfg.has_unit[id - 1]) {
            CockpitNvs::format_mac(s_pairing_cfg.unit_mac[id - 1], pmac, sizeof(pmac));
        }
        Serial.printf("  Unit %u (%s): %s | Paired=%s | Batt=%umV(%u%%) | RX=%lu TO=%lu | Warn=%u\n",
                      id, kNames[id - 1],
                      u.online ? "ONLINE" : "OFFLINE",
                      pmac,
                      u.batt_mv, u.batt_pct,
                      (unsigned long)u.rx_count,
                      (unsigned long)u.timeout_count,
                      (u.flags & PKT_FLAG_MAG_WARN) ? 1U : 0U);
    }
}

bool parse_tel_command(const char* line) {
    CockpitGameTelemetry_t parsed = {};
    if (!cockpit_parse_tel_line(line, &parsed)) {
        return false;
    }

    portENTER_CRITICAL(&s_hub_mux);
    s_game_tel.active     = true;
    s_game_tel.updated_ms = millis();
    s_game_tel.speed_x10  = parsed.speed_x10;
    s_game_tel.rpm        = parsed.rpm;
    s_game_tel.gear       = parsed.gear;
    s_game_tel.temp_c     = parsed.temp_c;
    s_game_tel.fuel_pct   = parsed.fuel_pct;
    portEXIT_CRITICAL(&s_hub_mux);
    return true;
}

void handle_serial_cli() {
    static char line[96];
    static size_t pos = 0;

    while (Serial.available() > 0) {
        char c = (char)Serial.read();
        if (c == '\r') continue;
        if (c == '\n') {
            line[pos] = '\0';
            pos = 0;
            if (strcasecmp(line, "PAIR") == 0) {
                portENTER_CRITICAL(&s_hub_mux);
                s_pairing_start_req = true;
                s_pairing_req_ms    = 60000U;
                s_pairing_mode      = true;
                portEXIT_CRITICAL(&s_hub_mux);
                Serial.println("[HUB] Pairing mode ACTIVE (60s) - put sticks & 7in display in Pair mode");
            } else if (strcasecmp(line, "UNPAIR") == 0) {
                portENTER_CRITICAL(&s_hub_mux);
                s_unpair_req = true;
                portEXIT_CRITICAL(&s_hub_mux);
            } else if (strcasecmp(line, "STATUS") == 0) {
                portENTER_CRITICAL(&s_hub_mux);
                s_status_req = true;
                portEXIT_CRITICAL(&s_hub_mux);
            } else if (strcasecmp(line, "HELP") == 0) {
                Serial.println("Commands: PAIR | UNPAIR | STATUS | TEL <speed_kmh> <rpm> <gear> <temp_c> [fuel_pct] | HELP");
            } else if (strncasecmp(line, "TEL ", 4) == 0 || strncasecmp(line, "TEL\t", 4) == 0) {
                parse_tel_command(line);
            }
        } else if (pos + 1 < sizeof(line)) {
            line[pos++] = c;
        }
    }
}

void on_hub_espnow_recv(const uint8_t* mac_addr, const uint8_t* data, int data_len) {
    if (!mac_addr || !data || !s_rx_queue) {
        return;
    }
    if (!cockpit_packet_validate(data, (size_t)data_len)) {
        return;
    }
    RxQueueItem_t item;
    memcpy(item.src_mac, mac_addr, 6);
    memcpy(&item.pkt, data, sizeof(CockpitPacket_t));
    xQueueSend(s_rx_queue, &item, 0);
}

void hub_usb_tx_task(void* param) {
    (void)param;
    TickType_t last_wake = xTaskGetTickCount();
    const TickType_t period = pdMS_TO_TICKS(4);  // 250 Hz

    uint8_t  relay_remaining       = 0;
    uint8_t  relay_profile         = VEHICLE_EXCAVATOR;
    uint32_t next_relay_ms         = 0;
    uint32_t last_relay_trigger_ms = 0;
    uint8_t  last_relayed_profile  = 0xFF;
    uint32_t last_tel_tx_ms        = 0;
    bool     prev_mounted          = false;

    for (;;) {
        const uint32_t now_ms = millis();

        bool pairing_start  = false;
        uint32_t pair_dur   = 60000U;
        bool unpair_now     = false;
        bool status_now     = false;
        int8_t web_prof     = -1;

        portENTER_CRITICAL(&s_hub_mux);
        pairing_start       = s_pairing_start_req;
        s_pairing_start_req = false;
        pair_dur            = s_pairing_req_ms;
        unpair_now          = s_unpair_req;
        s_unpair_req        = false;
        status_now          = s_status_req;
        s_status_req        = false;
        web_prof            = s_web_relay_prof;
        s_web_relay_prof    = -1;
        if (pairing_start) {
            s_pairing_filter.start_pairing(now_ms, pair_dur);
            s_pairing_mode = true;
        }
        s_pairing_filter.tick(now_ms);
        if (s_pairing_mode && !s_pairing_filter.is_pairing()) {
            s_pairing_mode = false;
            Serial.println("[HUB] Pairing mode ended.");
        }
        portEXIT_CRITICAL(&s_hub_mux);

        if (unpair_now) {
            CockpitNvs::clear_dongle_pairing();
            CockpitNvs::load_dongle_pairing(s_pairing_cfg);
            portENTER_CRITICAL(&s_hub_mux);
            s_pairing_filter.clear_all();
            s_watchdog.reset();
            s_virtual_btns = 0;
            s_any_online   = false;
            s_any_mag_warn = false;
            portEXIT_CRITICAL(&s_hub_mux);
            Serial.println("[HUB] All unit pairings cleared.");
        }

        if (web_prof >= 0 && web_prof < VEHICLE_PROFILE_COUNT) {
            relay_profile         = (uint8_t)web_prof;
            last_relayed_profile  = (uint8_t)web_prof;
            relay_remaining       = 3U;
            next_relay_ms         = now_ms;
            last_relay_trigger_ms = now_ms;
        }

        RxQueueItem_t item;
        while (xQueueReceive(s_rx_queue, &item, 0) == pdTRUE) {
            if (item.pkt.unit_id < UNIT_ID_LEFT || item.pkt.unit_id > UNIT_ID_DISPLAY) {
                continue;
            }
            const uint8_t idx = (uint8_t)(item.pkt.unit_id - 1);

            portENTER_CRITICAL(&s_hub_mux);
            const HubPairingResult_t pair_res = s_pairing_filter.evaluate_rx(
                item.pkt.unit_id, item.pkt.flags, item.src_mac, now_ms);
            portEXIT_CRITICAL(&s_hub_mux);

            if (pair_res.newly_paired) {
                memcpy(s_pairing_cfg.unit_mac[idx], item.src_mac, 6);
                s_pairing_cfg.has_unit[idx] = true;
                CockpitNvs::save_dongle_unit_mac(item.pkt.unit_id, item.src_mac);
                char mac_str[18];
                CockpitNvs::format_mac(item.src_mac, mac_str, sizeof(mac_str));
                Serial.printf("[HUB] Paired Unit %u -> %s\n", item.pkt.unit_id, mac_str);
            }
            if (pair_res.send_pair_ack) {
                send_pairing_ack(item.src_mac, item.pkt.unit_id);
            }
            if (!pair_res.accepted) {
                continue;
            }

            portENTER_CRITICAL(&s_hub_mux);
            s_watchdog.on_packet(item.pkt, now_ms);
            portEXIT_CRITICAL(&s_hub_mux);

            if (item.pkt.unit_id == UNIT_ID_DISPLAY &&
                (item.pkt.flags & PKT_FLAG_PROFILE_CMD) != 0U) {
                const uint8_t prof = cockpit_flags_unpack_profile(item.pkt.flags);
                if (prof < VEHICLE_PROFILE_COUNT) {
                    const bool changed = (prof != last_relayed_profile);
                    const bool cooled  = (relay_remaining == 0U &&
                                          (uint32_t)(now_ms - last_relay_trigger_ms) > 400U);
                    if (changed || cooled) {
                        last_relayed_profile  = prof;
                        relay_profile         = prof;
                        relay_remaining       = 3U;
                        next_relay_ms         = now_ms;
                        last_relay_trigger_ms = now_ms;
                    }
                    portENTER_CRITICAL(&s_hub_mux);
                    s_pending_profile = (int8_t)prof;
                    portEXIT_CRITICAL(&s_hub_mux);
                }
            }
        }

        // Dispatch up to 3 spaced (20 ms) profile relay packets to Left & Right sticks
        if (relay_remaining > 0U && (int32_t)(now_ms - next_relay_ms) >= 0) {
            send_profile_relay(UNIT_ID_LEFT, relay_profile);
            send_profile_relay(UNIT_ID_RIGHT, relay_profile);
            relay_remaining--;
            next_relay_ms = now_ms + 20U;
        }

        // Enforce 300 ms per-unit stale-packet watchdog & snapshot local state
        int16_t  local_axes[3] = {};
        uint32_t local_btns    = 0;
        bool     local_dirty   = false;
        DongleUnitState_t u_left  = {};
        DongleUnitState_t u_right = {};
        DongleUnitState_t u_disp  = {};
        bool left_dirty = false;
        bool right_dirty = false;
        bool disp_dirty = false;

        portENTER_CRITICAL(&s_hub_mux);
        s_watchdog.tick(now_ms);
        u_left  = s_watchdog.unit(UNIT_ID_LEFT);
        u_right = s_watchdog.unit(UNIT_ID_RIGHT);
        u_disp  = s_watchdog.unit(UNIT_ID_DISPLAY);
        left_dirty  = s_watchdog.consume_dirty(UNIT_ID_LEFT);
        right_dirty = s_watchdog.consume_dirty(UNIT_ID_RIGHT);
        disp_dirty  = s_watchdog.consume_dirty(UNIT_ID_DISPLAY);
        for (int i = 0; i < 3; ++i) local_axes[i] = s_local_axes[i];
        local_btns    = s_local_btns;
        local_dirty   = s_local_dirty;
        s_local_dirty = false;
        portEXIT_CRITICAL(&s_hub_mux);

        const uint32_t virt_btns = u_disp.online ? (u_disp.buttons & 0x0FFFUL) : 0UL;
        s_virtual_btns = virt_btns;
        s_any_online   = u_left.online || u_right.online || u_disp.online;
        s_any_mag_warn = (u_left.online && (u_left.flags & PKT_FLAG_MAG_WARN) != 0U) ||
                         (u_right.online && (u_right.flags & PKT_FLAG_MAG_WARN) != 0U);

        // 5 Hz (200 ms) status + lever + game telemetry backchannel to 7" Display
        if ((uint32_t)(now_ms - last_tel_tx_ms) >= kTelTxPeriodMs) {
            last_tel_tx_ms = now_ms;
            send_display_telemetry(now_ms, local_axes);
        }

        if (status_now) {
            print_hub_status();
        }

        // Push updated HID reports across the 3 independent TinyUSB interfaces
        const bool mounted = DongleUsb::mounted();
        const bool just_mounted = (mounted && !prev_mounted);
        prev_mounted = mounted;

        if (mounted) {
            if (left_dirty || just_mounted) {
                DongleUsb::send_stick_report(UNIT_ID_LEFT, u_left.axes, u_left.buttons);
            }
            if (right_dirty || just_mounted) {
                DongleUsb::send_stick_report(UNIT_ID_RIGHT, u_right.axes, u_right.buttons);
            }
            if (local_dirty || disp_dirty || just_mounted) {
                const uint32_t combined = (local_btns & 0x0001FFFFUL) | ((virt_btns & 0x0FFFUL) << 17);
                DongleUsb::send_console_report(local_axes, combined);
            }
        }

        vTaskDelayUntil(&last_wake, period);
    }
}

}  // namespace

void TransportManager::begin(uint8_t unit_id, UnitConfig_t* cfg) {
    unit_id_  = unit_id;
    cfg_      = cfg;
    s_cfg_ptr = cfg;

    portENTER_CRITICAL(&s_hub_mux);
    s_pending_profile = -1;
    s_web_relay_prof  = -1;
    s_local_init      = false;
    s_local_dirty     = false;
    portEXIT_CRITICAL(&s_hub_mux);

    DongleUsb::begin();
    usb_ready_ = true;
    Serial.begin(115200);

    CockpitNvs::load_dongle_pairing(s_pairing_cfg);
    portENTER_CRITICAL(&s_hub_mux);
    s_pairing_filter.reset();
    for (uint8_t id = UNIT_ID_LEFT; id <= UNIT_ID_DISPLAY; ++id) {
        s_pairing_filter.load_slot(id, s_pairing_cfg.has_unit[id - 1], s_pairing_cfg.unit_mac[id - 1]);
    }
    s_watchdog.reset();
    portEXIT_CRITICAL(&s_hub_mux);
    s_rx_queue = xQueueCreate(32, sizeof(RxQueueItem_t));

    init_espnow();
    xTaskCreatePinnedToCore(hub_usb_tx_task, "hub_usb_tx", 4096, nullptr, 5, nullptr, 1);
}

void TransportManager::init_usb_hid() {}
void TransportManager::init_ble_hid() {}
void TransportManager::send_usb_hid(const int16_t axes[4], uint32_t buttons) {
    (void)axes;
    (void)buttons;
}
void TransportManager::send_ble_hid(const int16_t axes[4], uint32_t buttons, uint8_t batt_pct) {
    (void)axes;
    (void)buttons;
    (void)batt_pct;
}
void TransportManager::send_espnow(const int16_t axes[4], uint32_t buttons, uint16_t batt_mv,
                                   uint8_t batt_pct, bool mag_warn, bool usb_pwr) {
    (void)axes;
    (void)buttons;
    (void)batt_mv;
    (void)batt_pct;
    (void)mag_warn;
    (void)usb_pwr;
}

void TransportManager::init_espnow() {
    if (WiFi.getMode() == WIFI_OFF) {
        WiFi.mode(WIFI_STA);
        WiFi.disconnect(false, true);
        esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);
    }
    if (!espnow_ready_ && esp_now_init() == ESP_OK) {
        espnow_ready_ = true;
        esp_now_register_recv_cb(on_hub_espnow_recv);
    }
    if (espnow_ready_) {
        ensure_espnow_peer(kBroadcastMac);
        for (int i = 0; i < 4; ++i) {
            if (s_pairing_cfg.has_unit[i]) {
                ensure_espnow_peer(s_pairing_cfg.unit_mac[i]);
            }
        }
    }
}

void TransportManager::on_wifi_mode_changed() {
    init_espnow();
}

void TransportManager::trigger_pairing(uint32_t duration_ms) {
    portENTER_CRITICAL(&s_hub_mux);
    s_pairing_start_req = true;
    s_pairing_req_ms    = duration_ms;
    s_pairing_mode      = true;
    portEXIT_CRITICAL(&s_hub_mux);
    Serial.println("[HUB] Pairing mode ACTIVE (60s) - put sticks & 7in display in Pair mode");
}

void TransportManager::clear_pairing() {
    portENTER_CRITICAL(&s_hub_mux);
    s_unpair_req = true;
    portEXIT_CRITICAL(&s_hub_mux);
}

void TransportManager::get_pairing_diagnostics(PairingDiagnostics_t& out, uint32_t now_ms) const {
    memset(&out, 0, sizeof(out));
    out.is_hub = true;
    portENTER_CRITICAL(&s_hub_mux);
    out.pairing_active         = s_pairing_filter.is_pairing();
    out.pairing_remaining_ms   = s_pairing_filter.pairing_remaining_ms(now_ms);
    out.rejected_foreign_count = s_pairing_filter.rejected_foreign_count();
    for (uint8_t idx = 0; idx < 4; ++idx) {
        const uint8_t uid = (uint8_t)(idx + 1U);
        out.slots[idx].unit_id = uid;
        out.slots[idx].paired  = s_pairing_filter.get_unit_mac(uid, out.slots[idx].mac);
        const DongleUnitState_t& u = s_watchdog.unit(uid);
        out.slots[idx].online        = u.online;
        out.slots[idx].rx_count      = u.rx_count;
        out.slots[idx].timeout_count = u.timeout_count;
        out.slots[idx].batt_mv       = u.batt_mv;
        out.slots[idx].batt_pct      = u.batt_pct;
        out.slots[idx].mag_warn      = (u.flags & PKT_FLAG_MAG_WARN) != 0U;
        out.slots[idx].last_rx_age_ms = u.online ? (uint32_t)(now_ms - u.last_rx_ms) : 0U;
    }
    portEXIT_CRITICAL(&s_hub_mux);
}

void TransportManager::broadcast_profile(uint8_t profile_id) {
    if (profile_id >= VEHICLE_PROFILE_COUNT) {
        return;
    }
    portENTER_CRITICAL(&s_hub_mux);
    s_web_relay_prof = (int8_t)profile_id;
    portEXIT_CRITICAL(&s_hub_mux);
}

int8_t TransportManager::consume_pending_profile() {
    portENTER_CRITICAL(&s_hub_mux);
    const int8_t prof = s_pending_profile;
    s_pending_profile = -1;
    portEXIT_CRITICAL(&s_hub_mux);
    return prof;
}

bool TransportManager::get_latest_telemetry(CockpitTelemetryPacket_t& out) {
    (void)out;
    return false;
}

uint32_t TransportManager::get_virtual_buttons() const {
    return s_virtual_btns;
}

bool TransportManager::has_any_unit_online() const {
    return s_any_online;
}

bool TransportManager::has_any_mag_warn() const {
    return s_any_mag_warn;
}

bool TransportManager::is_pairing() const {
    return s_pairing_mode;
}

bool TransportManager::is_usb_mounted() const {
    return DongleUsb::mounted();
}

bool TransportManager::is_ble_connected() const {
    return false;
}

const char* TransportManager::active_transport_name() const {
    return DongleUsb::mounted() ? "USB-C Hub (3x HID + ESP-NOW)" : "USB-C Hub (Waiting Host)";
}

void TransportManager::send_state(const int16_t axes[4], uint32_t buttons, uint16_t batt_mv,
                                  uint8_t batt_pct, bool mag_warn, bool active_motion, uint32_t now_ms) {
    (void)batt_mv;
    (void)batt_pct;
    (void)mag_warn;
    (void)active_motion;
    (void)now_ms;

    handle_serial_cli();

    const uint32_t local_btns = buttons & 0x0001FFFFUL;
    portENTER_CRITICAL(&s_hub_mux);
    const bool changed = !s_local_init ||
                         s_local_axes[0] != axes[0] ||
                         s_local_axes[1] != axes[1] ||
                         s_local_axes[2] != axes[2] ||
                         s_local_btns != local_btns;
    if (changed) {
        s_local_axes[0] = axes[0];
        s_local_axes[1] = axes[1];
        s_local_axes[2] = axes[2];
        s_local_btns    = local_btns;
        s_local_init    = true;
        s_local_dirty   = true;
    }
    portEXIT_CRITICAL(&s_hub_mux);

    active_tx_ = DongleUsb::mounted() ? ACTIVE_TX_USB : ACTIVE_TX_NONE;
}

#else  // Wireless Stick Unit Build (unit_left / unit_right)

#include <USBHID.h>
#include <NimBLEDevice.h>
#include <NimBLEHIDDevice.h>

#include "hid_descriptors.h"

namespace {

class CockpitUsbDevice : public USBHIDDevice {
public:
    explicit CockpitUsbDevice(uint8_t unit_id) : unit_id_(unit_id) {
        if (unit_id_ == UNIT_ID_CONSOLE) {
            hid_.addDevice(this, sizeof(kHidDescConsole));
        } else {
            hid_.addDevice(this, sizeof(kHidDescStick));
        }
    }

    void begin() { hid_.begin(); }

    uint16_t _onGetDescriptor(uint8_t* dst) override {
        if (unit_id_ == UNIT_ID_CONSOLE) {
            memcpy(dst, kHidDescConsole, sizeof(kHidDescConsole));
            return sizeof(kHidDescConsole);
        }
        memcpy(dst, kHidDescStick, sizeof(kHidDescStick));
        return sizeof(kHidDescStick);
    }

    bool send(const int16_t axes[4], uint32_t buttons) {
        if (!hid_.ready()) return false;
        if (unit_id_ == UNIT_ID_CONSOLE) {
            CockpitHidConsoleReport_t rpt;
            rpt.axes[0] = axes[0];
            rpt.axes[1] = axes[1];
            rpt.axes[2] = axes[2];
            rpt.buttons = buttons;
            return hid_.SendReport(0, &rpt, sizeof(rpt));
        }
        CockpitHidStickReport_t rpt;
        for (int i = 0; i < 4; ++i) rpt.axes[i] = axes[i];
        rpt.buttons = buttons;
        return hid_.SendReport(0, &rpt, sizeof(rpt));
    }

private:
    uint8_t unit_id_;
    USBHID  hid_;
};

CockpitUsbDevice* s_usb_dev = nullptr;

TransportManager*        s_mgr_instance          = nullptr;
UnitConfig_t*            s_cfg_ptr               = nullptr;
uint8_t                  s_unit_id_copy          = 0;
UnitPairingFilter        s_unit_pairing;
portMUX_TYPE             s_rx_mux                = portMUX_INITIALIZER_UNLOCKED;
volatile int8_t          s_pending_profile       = -1;
volatile bool            s_save_dongle_pending   = false;
uint8_t                  s_pending_dongle_mac[6] = {};

void add_peer_if_needed(const uint8_t mac[6]) {
    if (esp_now_is_peer_exist(mac)) return;
    esp_now_peer_info_t peer = {};
    memcpy(peer.peer_addr, mac, 6);
    peer.channel = 0;
    peer.encrypt = false;
    esp_now_add_peer(&peer);
}

void on_unit_espnow_recv(const uint8_t* mac_addr, const uint8_t* data, int data_len) {
    if (!mac_addr || !data || !s_cfg_ptr) return;

    if (data_len == (int)sizeof(CockpitPacket_t) && cockpit_packet_validate(data, (size_t)data_len)) {
        CockpitPacket_t pkt;
        memcpy(&pkt, data, sizeof(pkt));
        const uint32_t now_ms = millis();

        portENTER_CRITICAL(&s_rx_mux);
        const UnitPairingResult_t res = s_unit_pairing.evaluate_rx(
            s_unit_id_copy, pkt.unit_id, pkt.flags, mac_addr, now_ms);
        if (res.newly_paired) {
            memcpy(s_pending_dongle_mac, mac_addr, 6);
            s_save_dongle_pending = true;
        }
        if (res.accept_profile_cmd) {
            const uint8_t prof = cockpit_flags_unpack_profile(pkt.flags);
            if (prof < VEHICLE_PROFILE_COUNT) {
                s_pending_profile = (int8_t)prof;
            }
        }
        portEXIT_CRITICAL(&s_rx_mux);
    }
}

NimBLEServer*         s_ble_server   = nullptr;
NimBLEHIDDevice*      s_ble_hid      = nullptr;
NimBLECharacteristic* s_ble_input    = nullptr;
bool                  s_ble_conn     = false;

class BleServerCb : public NimBLEServerCallbacks {
    void onConnect(NimBLEServer* pServer, NimBLEConnInfo& connInfo) override {
        (void)pServer;
        (void)connInfo;
        s_ble_conn = true;
    }
    void onDisconnect(NimBLEServer* pServer, NimBLEConnInfo& connInfo, int reason) override {
        (void)connInfo;
        (void)reason;
        s_ble_conn = false;
        if (pServer) pServer->startAdvertising();
    }
};

BleServerCb s_ble_cb;

}  // namespace

void TransportManager::begin(uint8_t unit_id, UnitConfig_t* cfg) {
    unit_id_       = unit_id;
    cfg_           = cfg;
    s_mgr_instance = this;
    s_cfg_ptr      = cfg;
    s_unit_id_copy = unit_id;

    portENTER_CRITICAL(&s_rx_mux);
    s_pending_profile     = -1;
    s_save_dongle_pending = false;
    s_unit_pairing.reset(cfg_ && cfg_->has_dongle_mac, cfg_ ? cfg_->dongle_mac : nullptr);
    portEXIT_CRITICAL(&s_rx_mux);

    init_usb_hid();
    init_espnow();

    if (cfg_ && cfg_->transport_mode == TRANSPORT_BLE) {
        init_ble_hid();
    }
}

void TransportManager::init_usb_hid() {
    if (usb_ready_) return;
    s_usb_dev = new CockpitUsbDevice(unit_id_);
    s_usb_dev->begin();
    USB.VID(COCKPIT_USB_VID);
    USB.PID(COCKPIT_USB_PID);
    USB.manufacturerName(COCKPIT_USB_MANUFACTURER);
    USB.productName(COCKPIT_USB_PRODUCT);
    USB.serialNumber("__MAC__");
    USB.firmwareVersion(0x0100);
    usb_ready_ = USB.begin();
}

void TransportManager::init_espnow() {
    if (WiFi.getMode() == WIFI_OFF) {
        WiFi.mode(WIFI_STA);
        WiFi.disconnect(false, true);
        esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);
    }
    if (esp_now_init() == ESP_OK) {
        espnow_ready_ = true;
        esp_now_register_recv_cb(on_unit_espnow_recv);
        static const uint8_t kBroadcastMac[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
        add_peer_if_needed(kBroadcastMac);
        if (cfg_ && cfg_->has_dongle_mac) {
            add_peer_if_needed(cfg_->dongle_mac);
        }
    }
}

void TransportManager::on_wifi_mode_changed() {
    if (!espnow_ready_) {
        init_espnow();
    } else if (cfg_ && cfg_->has_dongle_mac) {
        add_peer_if_needed(cfg_->dongle_mac);
    }
}

void TransportManager::init_ble_hid() {
    if (ble_started_) return;
    ble_started_ = true;

    NimBLEDevice::init(COCKPIT_USB_PRODUCT);
    NimBLEDevice::setSecurityAuth(true, false, true);

    s_ble_server = NimBLEDevice::createServer();
    s_ble_server->setCallbacks(&s_ble_cb);

    s_ble_hid = new NimBLEHIDDevice(s_ble_server);
    s_ble_input = s_ble_hid->getInputReport(1);

    s_ble_hid->setManufacturer(COCKPIT_USB_MANUFACTURER);
    s_ble_hid->setPnp(0x02, COCKPIT_USB_VID, COCKPIT_USB_PID, 0x0100);
    s_ble_hid->setHidInfo(0x00, 0x01);

    if (unit_id_ == UNIT_ID_CONSOLE) {
        s_ble_hid->setReportMap((uint8_t*)kBleHidDescConsole, sizeof(kBleHidDescConsole));
    } else {
        s_ble_hid->setReportMap((uint8_t*)kBleHidDescStick, sizeof(kBleHidDescStick));
    }
    s_ble_server->start();

    NimBLEAdvertising* adv = NimBLEDevice::getAdvertising();
    adv->setAppearance(HID_GAMEPAD);
    adv->addServiceUUID(s_ble_hid->getHidService()->getUUID());
    adv->start();
}

void TransportManager::trigger_pairing(uint32_t duration_ms) {
    const uint32_t now_ms = millis();
    pairing_active_       = true;
    pairing_until_ms_     = now_ms + duration_ms;
    portENTER_CRITICAL(&s_rx_mux);
    s_unit_pairing.start_pairing(now_ms, duration_ms);
    portEXIT_CRITICAL(&s_rx_mux);
}

void TransportManager::clear_pairing() {
    portENTER_CRITICAL(&s_rx_mux);
    s_save_dongle_pending = false;
    s_unit_pairing.reset(false, nullptr);
    portEXIT_CRITICAL(&s_rx_mux);
    pairing_active_ = false;
    if (cfg_) {
        cfg_->has_dongle_mac = false;
        memset(cfg_->dongle_mac, 0, sizeof(cfg_->dongle_mac));
        CockpitNvs::save_unit_config(*cfg_);
    }
}

void TransportManager::get_pairing_diagnostics(PairingDiagnostics_t& out, uint32_t now_ms) const {
    memset(&out, 0, sizeof(out));
    out.is_hub = false;
    portENTER_CRITICAL(&s_rx_mux);
    out.pairing_active         = s_unit_pairing.is_pairing();
    out.rejected_foreign_count = s_unit_pairing.rejected_foreign_count();
    out.has_dongle_mac         = s_unit_pairing.get_dongle_mac(out.dongle_mac);
    portEXIT_CRITICAL(&s_rx_mux);
    if (out.pairing_active) {
        const int32_t rem = (int32_t)(pairing_until_ms_ - now_ms);
        out.pairing_remaining_ms = (rem > 0) ? (uint32_t)rem : 0U;
    }
}

void TransportManager::broadcast_profile(uint8_t profile_id) {
    if (profile_id >= VEHICLE_PROFILE_COUNT) {
        return;
    }
    profile_burst_id_       = profile_id;
    profile_burst_active_   = true;
    profile_burst_until_ms_ = millis() + 250U;
    last_profile_espnow_ms_ = 0U;
}

int8_t TransportManager::consume_pending_profile() {
    portENTER_CRITICAL(&s_rx_mux);
    const int8_t prof = s_pending_profile;
    s_pending_profile = -1;
    portEXIT_CRITICAL(&s_rx_mux);
    return prof;
}

bool TransportManager::get_latest_telemetry(CockpitTelemetryPacket_t& out) {
    (void)out;
    return false;
}

uint32_t TransportManager::get_virtual_buttons() const {
    return 0U;
}

bool TransportManager::has_any_unit_online() const {
    return false;
}

bool TransportManager::has_any_mag_warn() const {
    return false;
}

bool TransportManager::is_pairing() const {
    return pairing_active_;
}

bool TransportManager::is_usb_mounted() const {
    return usb_ready_ && (bool)USB;
}

bool TransportManager::is_ble_connected() const {
    return ble_started_ && s_ble_conn;
}

const char* TransportManager::active_transport_name() const {
    switch (active_tx_) {
        case ACTIVE_TX_USB:    return "USB-C Wired (250 Hz)";
        case ACTIVE_TX_ESPNOW: return "Wireless Dongle (ESP-NOW)";
        case ACTIVE_TX_BLE:    return "Bluetooth Gamepad (BLE)";
        default:               return "Idle / Standby";
    }
}

void TransportManager::send_usb_hid(const int16_t axes[4], uint32_t buttons) {
    if (s_usb_dev) {
        s_usb_dev->send(axes, buttons);
    }
}

void TransportManager::send_ble_hid(const int16_t axes[4], uint32_t buttons, uint8_t batt_pct) {
    if (!s_ble_input || !s_ble_conn) return;
    s_ble_hid->setBatteryLevel(batt_pct);
    if (unit_id_ == UNIT_ID_CONSOLE) {
        CockpitHidConsoleReport_t rpt;
        rpt.axes[0] = axes[0];
        rpt.axes[1] = axes[1];
        rpt.axes[2] = axes[2];
        rpt.buttons = buttons;
        s_ble_input->setValue((const uint8_t*)&rpt, sizeof(rpt));
    } else {
        CockpitHidStickReport_t rpt;
        for (int i = 0; i < 4; ++i) rpt.axes[i] = axes[i];
        rpt.buttons = buttons;
        s_ble_input->setValue((const uint8_t*)&rpt, sizeof(rpt));
    }
    s_ble_input->notify();
}

void TransportManager::send_espnow(const int16_t axes[4], uint32_t buttons, uint16_t batt_mv,
                                   uint8_t batt_pct, bool mag_warn, bool usb_pwr) {
    if (!espnow_ready_) return;

    CockpitPacket_t pkt = {};
    pkt.unit_id  = unit_id_;
    pkt.seq      = seq_++;
    for (int i = 0; i < 4; ++i) pkt.axes[i] = axes[i];
    pkt.buttons  = buttons;
    pkt.batt_mv  = usb_pwr ? 0U : batt_mv;
    pkt.batt_pct = batt_pct;
    pkt.flags    = (mag_warn ? (uint8_t)PKT_FLAG_MAG_WARN : (uint8_t)0U) |
                   (usb_pwr  ? (uint8_t)PKT_FLAG_USB_PWR  : (uint8_t)0U) |
                   (pairing_active_ ? (uint8_t)PKT_FLAG_PAIRING : (uint8_t)0U);
    if (profile_burst_active_) {
        pkt.flags |= (uint8_t)(PKT_FLAG_PROFILE_CMD | cockpit_flags_pack_profile(profile_burst_id_));
    }
    cockpit_packet_finalize(&pkt);

    static const uint8_t kBroadcastMac[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
    const uint8_t* dest = (pairing_active_ || !cfg_ || !cfg_->has_dongle_mac)
                              ? kBroadcastMac
                              : cfg_->dongle_mac;
    esp_now_send(dest, (const uint8_t*)&pkt, sizeof(pkt));
}

void TransportManager::send_state(const int16_t axes[4], uint32_t buttons, uint16_t batt_mv,
                                  uint8_t batt_pct, bool mag_warn, bool active_motion, uint32_t now_ms) {
    bool save_new_dongle = false;
    uint8_t new_dongle_mac[6] = {};
    portENTER_CRITICAL(&s_rx_mux);
    s_unit_pairing.tick(now_ms);
    pairing_active_ = s_unit_pairing.is_pairing();
    if (s_save_dongle_pending) {
        s_save_dongle_pending = false;
        memcpy(new_dongle_mac, s_pending_dongle_mac, 6);
        save_new_dongle = true;
    }
    portEXIT_CRITICAL(&s_rx_mux);

    if (save_new_dongle && cfg_) {
        memcpy(cfg_->dongle_mac, new_dongle_mac, 6);
        cfg_->has_dongle_mac = true;
        add_peer_if_needed(new_dongle_mac);
        CockpitNvs::save_unit_config(*cfg_);
    }

    if (profile_burst_active_ && (int32_t)(now_ms - profile_burst_until_ms_) >= 0) {
        profile_burst_active_ = false;
    }

    uint32_t interval_ms = active_motion ? 4U : 50U;
    if (profile_burst_active_ && interval_ms > 20U) {
        interval_ms = 20U;
    }
    const bool burst_immediate = (profile_burst_active_ && last_profile_espnow_ms_ == 0U);
    if (!burst_immediate && (uint32_t)(now_ms - last_tx_ms_) < interval_ms) {
        return;
    }
    last_tx_ms_ = now_ms;

    const bool usb_mounted = is_usb_mounted();
    const uint8_t mode = cfg_ ? cfg_->transport_mode : (uint8_t)TRANSPORT_AUTO;

    if (mode == TRANSPORT_USB || (mode == TRANSPORT_AUTO && usb_mounted)) {
        active_tx_ = ACTIVE_TX_USB;
        if (usb_mounted) {
            send_usb_hid(axes, buttons);
        }
        if (profile_burst_active_ &&
            (last_profile_espnow_ms_ == 0U || (uint32_t)(now_ms - last_profile_espnow_ms_) >= 20U)) {
            last_profile_espnow_ms_ = now_ms;
            send_espnow(axes, buttons, batt_mv, batt_pct, mag_warn, usb_mounted);
        }
        return;
    }

    if (mode == TRANSPORT_BLE) {
        if (!ble_started_) {
            init_ble_hid();
        }
        active_tx_ = ACTIVE_TX_BLE;
        send_ble_hid(axes, buttons, batt_pct);
        if (profile_burst_active_ &&
            (last_profile_espnow_ms_ == 0U || (uint32_t)(now_ms - last_profile_espnow_ms_) >= 20U)) {
            last_profile_espnow_ms_ = now_ms;
            send_espnow(axes, buttons, batt_mv, batt_pct, mag_warn, usb_mounted);
        }
        return;
    }

    active_tx_ = ACTIVE_TX_ESPNOW;
    if (profile_burst_active_) {
        last_profile_espnow_ms_ = now_ms;
    }
    send_espnow(axes, buttons, batt_mv, batt_pct, mag_warn, usb_mounted);
}

#endif
