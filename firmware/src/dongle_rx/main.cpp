#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "axis_shaping.h"
#include "cockpit_pins.h"
#include "cockpit_protocol.h"
#include "input_logic.h"
#include "common/pairing_nvs.h"
#include "common/status_led.h"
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

static const uint8_t  kBroadcastMac[6]   = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
static constexpr uint32_t kGameTelExpiryMs = 5000U;
static constexpr uint32_t kTelTxPeriodMs   = 200U;

QueueHandle_t         s_rx_queue             = nullptr;
DongleWatchdog        s_watchdog(300);
DonglePairingConfig_t s_pairing_cfg          = {};
HubPairingFilter      s_pairing_filter(true);
volatile bool         s_pairing_mode         = false;
StatusLed             s_led(21, false);  // XIAO ESP32-S3 user LED on GPIO21 (active-low)
volatile uint8_t      s_active_profile       = VEHICLE_EXCAVATOR;
portMUX_TYPE          s_tel_mux              = portMUX_INITIALIZER_UNLOCKED;
GameTelemetryState_t  s_game_tel             = {};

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

void send_console_telemetry(uint32_t now_ms) {
    const DongleUnitState_t& u_left  = s_watchdog.unit(UNIT_ID_LEFT);
    const DongleUnitState_t& u_right = s_watchdog.unit(UNIT_ID_RIGHT);
    const DongleUnitState_t& u_con   = s_watchdog.unit(UNIT_ID_CONSOLE);

    CockpitTelemetryPacket_t tel = {};
    tel.active_profile = (s_active_profile < VEHICLE_PROFILE_COUNT) ? s_active_profile : (uint8_t)VEHICLE_EXCAVATOR;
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
        tel.lever_pct[i] = u_con.online ? cockpit_axis_to_pct(u_con.axes[i]) : 50U;
    }

    GameTelemetryState_t gt;
    portENTER_CRITICAL(&s_tel_mux);
    gt = s_game_tel;
    portEXIT_CRITICAL(&s_tel_mux);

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

void on_espnow_recv(const uint8_t* mac_addr, const uint8_t* data, int data_len) {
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

void enter_pairing_mode(uint32_t duration_ms = 60000U) {
    s_pairing_filter.start_pairing(millis(), duration_ms);
    s_pairing_mode = true;
    Serial.println("[DONGLE] Pairing mode ACTIVE (60s) - press Config/Pair on units");
}

void print_status() {
    uint8_t my_mac[6] = {};
    WiFi.macAddress(my_mac);
    char mac_str[18];
    CockpitNvs::format_mac(my_mac, mac_str, sizeof(mac_str));
    Serial.printf("[DONGLE] MAC=%s USB=%s Pairing=%s Mode=%u\n",
                  mac_str,
                  DongleUsb::mounted() ? "MOUNTED" : "WAIT",
                  s_pairing_mode ? "ON" : "OFF",
                  (unsigned)s_active_profile);
    const char* names[4] = {"Left Stick", "Right Stick", "Side Console", "7in Display"};
    for (uint8_t id = UNIT_ID_LEFT; id <= UNIT_ID_DISPLAY; ++id) {
        const DongleUnitState_t& u = s_watchdog.unit(id);
        char pmac[18] = "UNPAIRED";
        if (s_pairing_cfg.has_unit[id - 1]) {
            CockpitNvs::format_mac(s_pairing_cfg.unit_mac[id - 1], pmac, sizeof(pmac));
        }
        Serial.printf("  Unit %u (%s): %s | Paired=%s | Batt=%umV(%u%%) | RX=%lu TO=%lu | Warn=%u\n",
                      id, names[id - 1],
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

    portENTER_CRITICAL(&s_tel_mux);
    s_game_tel.active     = true;
    s_game_tel.updated_ms = millis();
    s_game_tel.speed_x10  = parsed.speed_x10;
    s_game_tel.rpm        = parsed.rpm;
    s_game_tel.gear       = parsed.gear;
    s_game_tel.temp_c     = parsed.temp_c;
    s_game_tel.fuel_pct   = parsed.fuel_pct;
    portEXIT_CRITICAL(&s_tel_mux);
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
                enter_pairing_mode();
            } else if (strcasecmp(line, "UNPAIR") == 0) {
                CockpitNvs::clear_dongle_pairing();
                CockpitNvs::load_dongle_pairing(s_pairing_cfg);
                s_pairing_filter.clear_all();
                Serial.println("[DONGLE] All unit pairings cleared.");
            } else if (strcasecmp(line, "STATUS") == 0) {
                print_status();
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

void usb_hid_tx_task(void* param) {
    (void)param;
    TickType_t last_wake = xTaskGetTickCount();
    const TickType_t period = pdMS_TO_TICKS(4);  // 250 Hz

    uint8_t  relay_remaining      = 0;
    uint8_t  relay_profile        = VEHICLE_EXCAVATOR;
    uint32_t next_relay_ms        = 0;
    uint32_t last_relay_trigger_ms = 0;
    uint32_t last_tel_tx_ms       = 0;

    for (;;) {
        const uint32_t now_ms = millis();

        s_pairing_filter.tick(now_ms);
        if (s_pairing_mode && !s_pairing_filter.is_pairing()) {
            s_pairing_mode = false;
            Serial.println("[DONGLE] Pairing mode ended.");
        }

        RxQueueItem_t item;
        while (xQueueReceive(s_rx_queue, &item, 0) == pdTRUE) {
            const HubPairingResult_t pair_res = s_pairing_filter.evaluate_rx(
                item.pkt.unit_id, item.pkt.flags, item.src_mac, now_ms);

            if (pair_res.newly_paired) {
                const uint8_t idx = (uint8_t)(item.pkt.unit_id - 1);
                memcpy(s_pairing_cfg.unit_mac[idx], item.src_mac, 6);
                s_pairing_cfg.has_unit[idx] = true;
                CockpitNvs::save_dongle_unit_mac(item.pkt.unit_id, item.src_mac);
                char mac_str[18];
                CockpitNvs::format_mac(item.src_mac, mac_str, sizeof(mac_str));
                Serial.printf("[DONGLE] Paired Unit %u -> %s\n", item.pkt.unit_id, mac_str);
            }
            if (pair_res.send_pair_ack) {
                send_pairing_ack(item.src_mac, item.pkt.unit_id);
            }

            if (pair_res.accepted) {
                s_watchdog.on_packet(item.pkt, now_ms);

                if ((item.pkt.unit_id == UNIT_ID_CONSOLE || item.pkt.unit_id == UNIT_ID_DISPLAY) &&
                    (item.pkt.flags & PKT_FLAG_PROFILE_CMD) != 0U) {
                    const uint8_t prof = cockpit_flags_unpack_profile(item.pkt.flags);
                    if (prof < VEHICLE_PROFILE_COUNT) {
                        const bool changed = (prof != s_active_profile);
                        const bool cooled  = (relay_remaining == 0U &&
                                              (uint32_t)(now_ms - last_relay_trigger_ms) > 400U);
                        s_active_profile = prof;
                        if (changed || cooled) {
                            relay_profile         = prof;
                            relay_remaining       = 3U;
                            next_relay_ms         = now_ms;
                            last_relay_trigger_ms = now_ms;
                        }
                    }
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

        // 5 Hz (200 ms) status + live game telemetry backchannel to Side Console
        if ((uint32_t)(now_ms - last_tel_tx_ms) >= kTelTxPeriodMs) {
            last_tel_tx_ms = now_ms;
            send_console_telemetry(now_ms);
        }

        // Enforce 300 ms per-unit stale-packet watchdog
        s_watchdog.tick(now_ms);

        // Push updated HID reports across the 3 independent TinyUSB interfaces
        if (DongleUsb::mounted()) {
            for (uint8_t id = UNIT_ID_LEFT; id <= UNIT_ID_RIGHT; ++id) {
                if (s_watchdog.consume_dirty(id)) {
                    const DongleUnitState_t& u = s_watchdog.unit(id);
                    DongleUsb::send_stick_report(id, u.axes, u.buttons);
                }
            }
            const bool con_dirty  = s_watchdog.consume_dirty(UNIT_ID_CONSOLE);
            const bool disp_dirty = s_watchdog.consume_dirty(UNIT_ID_DISPLAY);
            if (con_dirty || disp_dirty) {
                const DongleUnitState_t& u_con  = s_watchdog.unit(UNIT_ID_CONSOLE);
                const DongleUnitState_t& u_disp = s_watchdog.unit(UNIT_ID_DISPLAY);
                const uint32_t virt = u_disp.online ? ((u_disp.buttons & 0x0FFFUL) << 17) : 0UL;
                const uint32_t combined = (u_con.buttons & 0x0001FFFFUL) | virt;
                DongleUsb::send_console_report(u_con.axes, combined);
            }
        }

        vTaskDelayUntil(&last_wake, period);
    }
}

}  // namespace

void setup() {
    pinMode(CockpitPins::DONGLE_PAIR_BTN, INPUT_PULLUP);
    s_led.begin();

    DongleUsb::begin();
    Serial.begin(115200);

    CockpitNvs::load_dongle_pairing(s_pairing_cfg);
    for (uint8_t id = UNIT_ID_LEFT; id <= UNIT_ID_DISPLAY; ++id) {
        s_pairing_filter.load_slot(id, s_pairing_cfg.has_unit[id - 1], s_pairing_cfg.unit_mac[id - 1]);
    }
    s_watchdog.reset();
    s_rx_queue = xQueueCreate(32, sizeof(RxQueueItem_t));

    WiFi.mode(WIFI_STA);
    WiFi.disconnect(false, true);
    esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);

    if (esp_now_init() == ESP_OK) {
        esp_now_register_recv_cb(on_espnow_recv);
        ensure_espnow_peer(kBroadcastMac);
        for (int i = 0; i < 4; ++i) {
            if (s_pairing_cfg.has_unit[i]) {
                ensure_espnow_peer(s_pairing_cfg.unit_mac[i]);
            }
        }
    }

    xTaskCreatePinnedToCore(usb_hid_tx_task, "usb_hid_tx", 4096, nullptr, 5, nullptr, 1);
}

void loop() {
    static uint32_t btn_down_ms = 0;
    static bool btn_triggered = false;

    const uint32_t now_ms = millis();
    handle_serial_cli();

    // Hold BOOT/Pair button for 2 seconds to enter pairing mode
    if (digitalRead(CockpitPins::DONGLE_PAIR_BTN) == LOW) {
        if (btn_down_ms == 0) {
            btn_down_ms = now_ms;
            btn_triggered = false;
        } else if (!btn_triggered && (now_ms - btn_down_ms) >= 2000U) {
            btn_triggered = true;
            enter_pairing_mode();
        }
    } else {
        btn_down_ms = 0;
        btn_triggered = false;
    }

    bool any_online = false;
    bool any_warn = false;
    for (uint8_t id = UNIT_ID_LEFT; id <= UNIT_ID_DISPLAY; ++id) {
        const DongleUnitState_t& u = s_watchdog.unit(id);
        if (u.online) {
            any_online = true;
            if (u.flags & PKT_FLAG_MAG_WARN) {
                any_warn = true;
            }
        }
    }

    if (s_pairing_mode) {
        s_led.set_pattern(LED_PAIRING);
    } else if (any_warn) {
        s_led.set_pattern(LED_WARN_MAG);
    } else if (any_online) {
        s_led.set_pattern(LED_CONNECTED);
    } else {
        s_led.set_pattern(LED_SEARCHING);
    }
    s_led.update(now_ms);

    delay(10);
}
