#include "web_configurator.h"

#include <Arduino.h>
#include <ESPmDNS.h>
#include <Update.h>
#include <WebServer.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <stdio.h>
#include <string.h>

#include "axis_shaping.h"
#include "web_ui_html.h"

namespace {
WebServer s_server(80);

void append_json_escaped(String& dst, const char* s) {
    if (!s) return;
    while (*s) {
        const char c = *s++;
        if (c == '"' || c == '\\') {
            dst += '\\';
            dst += c;
        } else if (c == '\n') {
            dst += "\\n";
        } else if (c == '\r') {
            dst += "\\r";
        } else if (c == '\t') {
            dst += "\\t";
        } else if ((uint8_t)c >= 0x20U) {
            dst += c;
        }
    }
}
}

const char* WebConfigurator::unit_title() const {
    switch (unit_id_) {
        case UNIT_ID_LEFT:    return "Left Excavator Stick";
        case UNIT_ID_RIGHT:   return "Right Excavator Stick";
        case UNIT_ID_CONSOLE: return "Heavy Equipment Side Console";
        default:              return "HeavySim Unit";
    }
}

const char* WebConfigurator::axis_label(uint8_t idx) const {
    if (unit_id_ == UNIT_ID_LEFT) {
        const char* names[4] = {"Swing (Left / Right)", "Stick (In / Out)", "Tiltrotator Tilt", "Grapple / Thumb"};
        return (idx < 4) ? names[idx] : "Aux";
    }
    if (unit_id_ == UNIT_ID_RIGHT) {
        const char* names[4] = {"Bucket (Curl / Dump)", "Boom (Up / Down)", "Tiltrotator 360 Rotate", "Aux / Boom Offset"};
        return (idx < 4) ? names[idx] : "Aux";
    }
    const char* names[4] = {"Hand Throttle", "Aux Lever 1", "Aux Lever 2 (Opt. GPIO4)", "Unused"};
    return (idx < 4) ? names[idx] : "Aux";
}

void WebConfigurator::begin(uint8_t unit_id, UnitConfig_t* cfg, TransportManager* tx_mgr) {
    unit_id_ = unit_id;
    cfg_     = cfg;
    tx_mgr_  = tx_mgr;
}

void WebConfigurator::start(const char* trigger_reason) {
    if (active_ || !cfg_) return;
    snprintf(boot_reason_, sizeof(boot_reason_), "%s",
             (trigger_reason && trigger_reason[0] != '\0') ? trigger_reason : "Manual Toggle");

    const bool has_sta = (cfg_->wifi_ssid[0] != '\0');
    WiFi.mode(has_sta ? WIFI_AP_STA : WIFI_AP);
    // Lock SoftAP to channel 1 so ESP-NOW links stay active during configuration
    WiFi.softAP("HeavySim-Setup", nullptr, 1);

    if (has_sta) {
        WiFi.begin(cfg_->wifi_ssid, cfg_->wifi_pass);
    }

    MDNS.begin("heavysim");
    MDNS.addService("http", "tcp", 80);

    register_routes();
    s_server.begin();
    active_ = true;

    if (tx_mgr_) {
        tx_mgr_->on_wifi_mode_changed();
    }
}

void WebConfigurator::stop() {
    if (!active_) return;
    s_server.stop();
    MDNS.end();
    WiFi.softAPdisconnect(true);
    WiFi.mode(WIFI_STA);
    WiFi.disconnect(false, true);
    esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);
    active_     = false;
    cal_active_ = false;

    if (tx_mgr_) {
        tx_mgr_->on_wifi_mode_changed();
    }
}

void WebConfigurator::feed_calibration(const int32_t raw_axes[4]) {
    if (!cal_active_ || !cfg_) return;
    const uint8_t count = (unit_id_ == UNIT_ID_CONSOLE) ? 3 : 4;
    for (uint8_t i = 0; i < count; ++i) {
        if (cfg_->axes[i].is_14bit_angle) {
            // Track signed unwrapped delta around captured center
            int32_t d = mt6701_unwrap_delta((uint16_t)(raw_axes[i] & 0x3FFF),
                                            (uint16_t)(cal_ctr_[i] & 0x3FFF));
            if (d < cal_min_[i]) cal_min_[i] = d;
            if (d > cal_max_[i]) cal_max_[i] = d;
        } else {
            if (raw_axes[i] < cal_min_[i]) cal_min_[i] = raw_axes[i];
            if (raw_axes[i] > cal_max_[i]) cal_max_[i] = raw_axes[i];
        }
    }
}

void WebConfigurator::handle_client(const LiveTelemetry_t& live) {
    last_live_ = live;
    if (!active_) return;
    s_server.handleClient();
}

String WebConfigurator::build_pairing_json() const {
    uint8_t my_mac[6] = {};
    WiFi.macAddress(my_mac);
    char mac_str[18] = {};
    CockpitNvs::format_mac(my_mac, mac_str, sizeof(mac_str));

    PairingDiagnostics_t diag = {};
    if (tx_mgr_) {
        tx_mgr_->get_pairing_diagnostics(diag, millis());
    }

    char dongle_str[18] = "";
    if (diag.has_dongle_mac) {
        CockpitNvs::format_mac(diag.dongle_mac, dongle_str, sizeof(dongle_str));
    } else if (cfg_ && cfg_->has_dongle_mac) {
        CockpitNvs::format_mac(cfg_->dongle_mac, dongle_str, sizeof(dongle_str));
    }

    String json = "{";
    json += "\"unit_id\":" + String(unit_id_);
    json += ",\"is_hub\":" + String(diag.is_hub ? "true" : "false");
    json += ",\"mac\":\"" + String(mac_str) + "\"";
    json += ",\"ap_ip\":\"" + WiFi.softAPIP().toString() + "\"";
    json += ",\"pairing_active\":" + String(diag.pairing_active ? "true" : "false");
    json += ",\"pairing_rem_s\":" + String((diag.pairing_remaining_ms + 999U) / 1000U);
    json += ",\"rejected_foreign\":" + String((unsigned long)diag.rejected_foreign_count);
    json += ",\"dongle_mac\":\"" + String(dongle_str) + "\"";
    json += ",\"slots\":[";
    static const char* kSlotNames[4] = {"Left Stick", "Right Stick", "Side Console", "7in Display"};
    for (uint8_t i = 0; i < 4; ++i) {
        if (i > 0) json += ",";
        const PairingSlotDiag_t& s = diag.slots[i];
        char smac[18] = "";
        if (s.paired) {
            CockpitNvs::format_mac(s.mac, smac, sizeof(smac));
        }
        const bool is_local_console = (diag.is_hub && s.unit_id == UNIT_ID_CONSOLE);
        json += "{";
        json += "\"unit_id\":" + String(s.unit_id);
        json += ",\"name\":\"" + String(kSlotNames[i]) + "\"";
        json += ",\"local\":" + String(is_local_console ? "true" : "false");
        json += ",\"paired\":" + String(s.paired ? "true" : "false");
        json += ",\"mac\":\"" + String(smac) + "\"";
        json += ",\"online\":" + String((is_local_console || s.online) ? "true" : "false");
        json += ",\"rx_count\":" + String((unsigned long)s.rx_count);
        json += ",\"timeout_count\":" + String((unsigned long)s.timeout_count);
        json += ",\"batt_pct\":" + String(s.batt_pct);
        json += ",\"mag_warn\":" + String(s.mag_warn ? "true" : "false");
        json += ",\"last_rx_age_ms\":" + String((unsigned long)s.last_rx_age_ms);
        json += "}";
    }
    json += "]}";
    return json;
}

void WebConfigurator::register_routes() {
    s_server.on("/", HTTP_GET, [this]() {
        s_server.send_P(200, "text/html", WEB_UI_HTML);
    });

    s_server.on("/api/pairing", HTTP_GET, [this]() {
        s_server.send(200, "application/json", build_pairing_json());
    });

    s_server.on("/api/unpair", HTTP_POST, [this]() {
        if (tx_mgr_) {
            tx_mgr_->clear_pairing();
        }
        s_server.send(200, "application/json", "{\"msg\":\"Cleared paired MAC locks.\"}");
    });

    s_server.on("/api/status", HTTP_GET, [this]() {
        uint8_t my_mac[6] = {};
        WiFi.macAddress(my_mac);
        char mac_str[18] = {};
        CockpitNvs::format_mac(my_mac, mac_str, sizeof(mac_str));

        PairingDiagnostics_t pdiag = {};
        if (tx_mgr_) {
            tx_mgr_->get_pairing_diagnostics(pdiag, millis());
        }

        char dongle_str[18] = "";
        if (pdiag.has_dongle_mac) {
            CockpitNvs::format_mac(pdiag.dongle_mac, dongle_str, sizeof(dongle_str));
        } else if (cfg_->has_dongle_mac) {
            CockpitNvs::format_mac(cfg_->dongle_mac, dongle_str, sizeof(dongle_str));
        }

        String json = "{";
        json += "\"unit_id\":" + String(unit_id_);
        json += ",\"unit_name\":\"";
        append_json_escaped(json, unit_title());
        json += "\"";
        json += ",\"is_hub\":" + String(pdiag.is_hub ? "true" : "false");
        json += ",\"boot_reason\":\"";
        append_json_escaped(json, boot_reason_);
        json += "\"";
        json += ",\"ap_ip\":\"" + WiFi.softAPIP().toString() + "\"";
        json += ",\"mac\":\"" + String(mac_str) + "\"";
        json += ",\"dongle_mac\":\"" + String(dongle_str) + "\"";
        json += ",\"pairing_active\":" + String(pdiag.pairing_active ? "true" : "false");
        json += ",\"pairing_rem_s\":" + String((pdiag.pairing_remaining_ms + 999U) / 1000U);
        json += ",\"rejected_foreign\":" + String((unsigned long)pdiag.rejected_foreign_count);
        json += ",\"link_text\":\"";
        append_json_escaped(json, tx_mgr_ ? tx_mgr_->active_transport_name() : "Standby");
        json += "\"";
        json += ",\"link_ok\":" + String((tx_mgr_ && tx_mgr_->active_transport() != ACTIVE_TX_NONE) ? "true" : "false");
        json += ",\"batt_mv\":" + String(last_live_.batt_mv);
        json += ",\"batt_pct\":" + String(last_live_.batt_pct);
        json += ",\"usb_pwr\":" + String(last_live_.usb_pwr ? "true" : "false");
        json += ",\"buttons\":" + String((unsigned long)last_live_.buttons);
        json += ",\"cal_active\":" + String(cal_active_ ? "true" : "false");
        json += ",\"pulse_mask\":" + String(cfg_->pulse_mask);
        json += ",\"pulse_ms\":" + String(cfg_->pulse_duration_ms);
        json += ",\"tx_mode\":" + String(cfg_->transport_mode);
        json += ",\"sleep_min\":" + String(cfg_->sleep_timeout_min);
        json += ",\"preset\":" + String((int)cfg_->preset);
        json += ",\"active_profile\":" + String((int)cfg_->active_profile);
        json += ",\"dark_mode\":" + String(cfg_->dark_mode ? "true" : "false");
        json += ",\"wifi_ssid\":\"";
        append_json_escaped(json, cfg_->wifi_ssid);
        json += "\"";
        json += ",\"profiles\":[";
        static const char* kProfNames[3] = {"Excavator", "Bulldozer", "Wheel Loader"};
        for (uint8_t p = 0; p < VEHICLE_PROFILE_COUNT; ++p) {
            if (p > 0) json += ",";
            const AxisShapingProfile_t& prof = cfg_->profiles[p];
            json += "{";
            json += "\"id\":" + String(p);
            json += ",\"name\":\"" + String(kProfNames[p]) + "\"";
            json += ",\"dz\":[";
            for (uint8_t i = 0; i < 4; ++i) {
                if (i > 0) json += ",";
                json += String(prof.deadzone_pct[i]);
            }
            json += "],\"expo\":[";
            for (uint8_t i = 0; i < 4; ++i) {
                if (i > 0) json += ",";
                json += String(prof.expo_pct[i]);
            }
            json += "],\"inv\":[";
            for (uint8_t i = 0; i < 4; ++i) {
                if (i > 0) json += ",";
                json += String(prof.inverted[i] ? "true" : "false");
            }
            json += "]}";
        }
        json += "]";
        json += ",\"axes\":[";

        for (uint8_t i = 0; i < 4; ++i) {
            if (i > 0) json += ",";
            const AxisConfig_t& ax = cfg_->axes[i];
            const char* mtxt = last_live_.mag_text[i] ? last_live_.mag_text[i] : "OK";
            json += "{";
            json += "\"label\":\"";
            append_json_escaped(json, axis_label(i));
            json += "\"";
            json += ",\"raw\":" + String(last_live_.raw_axes[i]);
            json += ",\"val\":" + String(last_live_.shaped_axes[i]);
            json += ",\"min\":" + String(ax.raw_min);
            json += ",\"ctr\":" + String(ax.raw_center);
            json += ",\"max\":" + String(ax.raw_max);
            json += ",\"dz\":" + String(ax.deadzone_pct);
            json += ",\"expo\":" + String(ax.expo_pct);
            json += ",\"inv\":" + String(ax.inverted ? "true" : "false");
            json += ",\"mag_warn\":" + String(last_live_.mag_warn[i] ? "true" : "false");
            json += ",\"mag_pct\":" + String(last_live_.mag_pct[i]);
            json += ",\"mag_text\":\"";
            append_json_escaped(json, mtxt);
            json += "\"";
            json += "}";
        }
        json += "]}";
        s_server.send(200, "application/json", json);
    });

    s_server.on("/api/calibrate", HTTP_POST, [this]() {
        const String step = s_server.arg("step");
        const uint8_t count = (unit_id_ == UNIT_ID_CONSOLE) ? 3 : 4;
        if (step == "center") {
            for (uint8_t i = 0; i < count; ++i) {
                cal_ctr_[i] = last_live_.raw_axes[i];
                cfg_->axes[i].raw_center = cal_ctr_[i];
            }
            const bool saved = CockpitNvs::save_unit_config(*cfg_);
            s_server.send(saved ? 200 : 500, "application/json",
                          saved ? "{\"msg\":\"Center captured! Click Step 2 to record full travel.\"}"
                                : "{\"msg\":\"NVS flash save failed.\"}");
        } else if (step == "start_range") {
            cal_active_ = true;
            for (uint8_t i = 0; i < count; ++i) {
                if (cfg_->axes[i].is_14bit_angle) {
                    cal_ctr_[i] = cfg_->axes[i].raw_center;
                    cal_min_[i] = 0;
                    cal_max_[i] = 0;
                } else {
                    cal_min_[i] = last_live_.raw_axes[i];
                    cal_max_[i] = last_live_.raw_axes[i];
                }
            }
            s_server.send(200, "application/json", "{\"msg\":\"Move every axis to its full limits, then click 3. Save.\"}");
        } else if (step == "save") {
            if (!cal_active_) {
                s_server.send(400, "application/json", "{\"msg\":\"Start Step 2 first.\"}");
                return;
            }
            for (uint8_t i = 0; i < count; ++i) {
                if (cfg_->axes[i].is_14bit_angle) {
                    if ((cal_max_[i] - cal_min_[i]) > 100) {
                        cfg_->axes[i].raw_min = (cal_ctr_[i] + cal_min_[i] + 16384) & 0x3FFF;
                        cfg_->axes[i].raw_max = (cal_ctr_[i] + cal_max_[i] + 16384) & 0x3FFF;
                    }
                } else if ((cal_max_[i] - cal_min_[i]) > 100) {
                    cfg_->axes[i].raw_min = cal_min_[i];
                    cfg_->axes[i].raw_max = cal_max_[i];
                }
            }
            cal_active_ = false;
            const bool saved = CockpitNvs::save_unit_config(*cfg_);
            s_server.send(saved ? 200 : 500, "application/json",
                          saved ? "{\"msg\":\"Calibration saved to memory!\"}"
                                : "{\"msg\":\"NVS flash save failed.\"}");
        } else {
            cal_active_ = false;
            s_server.send(200, "application/json", "{\"msg\":\"Calibration cancelled.\"}");
        }
    });

    s_server.on("/api/preset", HTTP_POST, [this]() {
        int id = s_server.arg("id").toInt();
        if (id < 0 || id > 2) id = 0;
        cfg_->preset = (ControlPresetId_t)id;
        apply_control_preset(unit_id_, cfg_->preset, cfg_->axes, cfg_->axis_map);
        const uint8_t ap = (cfg_->active_profile < VEHICLE_PROFILE_COUNT) ? cfg_->active_profile : 0U;
        for (uint8_t i = 0; i < 4; ++i) {
            cfg_->profiles[ap].deadzone_pct[i] = cfg_->axes[i].deadzone_pct;
            cfg_->profiles[ap].expo_pct[i]     = cfg_->axes[i].expo_pct;
            cfg_->profiles[ap].inverted[i]     = cfg_->axes[i].inverted;
        }
        const bool saved = CockpitNvs::save_unit_config(*cfg_);
        const char* names[3] = {"ISO Standard", "SAE Pattern", "Engcon Tiltrotator"};
        s_server.send(saved ? 200 : 500, "application/json",
                      saved ? (String("{\"msg\":\"Applied ") + names[id] + " preset.\"}")
                            : "{\"msg\":\"NVS flash save failed.\"}");
    });

    s_server.on("/api/profile", HTTP_POST, [this]() {
        const String p_str = s_server.hasArg("profile") ? s_server.arg("profile") : s_server.arg("id");
        if (p_str.length() == 0) {
            s_server.send(400, "application/json", "{\"msg\":\"Missing profile parameter.\"}");
            return;
        }
        const int p = p_str.toInt();
        if (p < 0 || p >= VEHICLE_PROFILE_COUNT) {
            s_server.send(400, "application/json", "{\"msg\":\"Invalid profile (0..2).\"}");
            return;
        }
        const bool do_reset = (s_server.arg("reset") == "1");
        if (do_reset) {
            AxisShapingProfile_t defaults[3];
            init_default_vehicle_profiles(unit_id_, defaults);
            cfg_->profiles[p] = defaults[p];
        }
        cfg_->active_profile = (uint8_t)p;
        apply_vehicle_profile(cfg_->axes, cfg_->profiles[p]);
        const bool saved = CockpitNvs::save_unit_config(*cfg_);
        if (unit_id_ == UNIT_ID_CONSOLE && tx_mgr_) {
            tx_mgr_->broadcast_profile((uint8_t)p);
        }
        static const char* kProfNames[3] = {"Excavator", "Bulldozer", "Wheel Loader"};
        String msg = do_reset
                         ? String("Restored default curves for ") + kProfNames[p] + "."
                         : String("Switched to ") + kProfNames[p] + " mode.";
        if (!saved) {
            msg = "Switched mode in RAM (NVS save failed).";
        }
        s_server.send(saved ? 200 : 500, "application/json",
                      String("{\"msg\":\"") + msg + "\",\"active_profile\":" + String(p) + "}");
    });

    auto handle_axes_tuning = [this]() {
        uint8_t target_p = (cfg_->active_profile < VEHICLE_PROFILE_COUNT) ? cfg_->active_profile : 0U;
        if (s_server.hasArg("profile")) {
            int req_p = s_server.arg("profile").toInt();
            if (req_p < 0 || req_p >= VEHICLE_PROFILE_COUNT) {
                s_server.send(400, "application/json", "{\"msg\":\"Invalid profile (0..2).\"}");
                return;
            }
            target_p = (uint8_t)req_p;
        }
        const uint8_t count = (unit_id_ == UNIT_ID_CONSOLE) ? 3 : 4;
        for (uint8_t i = 0; i < count; ++i) {
            if (s_server.hasArg("dz" + String(i))) {
                int dz = s_server.arg("dz" + String(i)).toInt();
                cfg_->profiles[target_p].deadzone_pct[i] = (uint8_t)constrain(dz, 0, 25);
            }
            if (s_server.hasArg("ex" + String(i))) {
                int ex = s_server.arg("ex" + String(i)).toInt();
                cfg_->profiles[target_p].expo_pct[i] = (uint8_t)constrain(ex, 0, 100);
            }
            if (s_server.hasArg("inv" + String(i))) {
                cfg_->profiles[target_p].inverted[i] = (s_server.arg("inv" + String(i)) == "1");
            }
        }
        if (target_p == cfg_->active_profile) {
            apply_vehicle_profile(cfg_->axes, cfg_->profiles[target_p]);
        }
        const bool saved = CockpitNvs::save_unit_config(*cfg_);
        s_server.send(saved ? 200 : 500, "application/json",
                      saved ? (String("{\"msg\":\"Axis tuning saved for profile ") + String(target_p) + ".\",\"saved_profile\":" + String(target_p) + "}")
                            : "{\"msg\":\"NVS flash save failed.\"}");
    };
    s_server.on("/api/tuning", HTTP_POST, handle_axes_tuning);
    s_server.on("/api/axes", HTTP_POST, handle_axes_tuning);

    s_server.on("/api/pulse", HTTP_POST, [this]() {
        cfg_->pulse_mask = (uint16_t)strtoul(s_server.arg("mask").c_str(), nullptr, 10);
        int ms = s_server.arg("ms").toInt();
        cfg_->pulse_duration_ms = (uint16_t)constrain(ms, 20, 250);
        const bool saved = CockpitNvs::save_unit_config(*cfg_);
        s_server.send(saved ? 200 : 500, "application/json",
                      saved ? "{\"msg\":\"Console switch modes saved.\"}"
                            : "{\"msg\":\"NVS flash save failed.\"}");
    });

    s_server.on("/api/system", HTTP_POST, [this]() {
        cfg_->transport_mode    = (uint8_t)constrain(s_server.arg("tx").toInt(), 0, 3);
        cfg_->sleep_timeout_min = (uint16_t)constrain(s_server.arg("sleep").toInt(), 0, 120);
        String ssid = s_server.arg("ssid");
        String pass = s_server.arg("pass");
        snprintf(cfg_->wifi_ssid, sizeof(cfg_->wifi_ssid), "%s", ssid.c_str());
        if (pass.length() > 0 || ssid.length() == 0) {
            snprintf(cfg_->wifi_pass, sizeof(cfg_->wifi_pass), "%s", pass.c_str());
        }
        const bool saved = CockpitNvs::save_unit_config(*cfg_);
        s_server.send(saved ? 200 : 500, "application/json",
                      saved ? "{\"msg\":\"System settings saved.\"}"
                            : "{\"msg\":\"NVS flash save failed.\"}");
    });

    s_server.on("/api/pair", HTTP_POST, [this]() {
        if (tx_mgr_) tx_mgr_->trigger_pairing(60000U);
        const char* msg = (unit_id_ == UNIT_ID_CONSOLE)
                              ? "{\"msg\":\"Hub pairing active for 60s. Put sticks and 7in display in Pair mode.\"}"
                              : "{\"msg\":\"Pairing beacon active for 60s. Put Console Hub in Pair mode.\"}";
        s_server.send(200, "application/json", msg);
    });

    s_server.on("/api/theme", HTTP_POST, [this]() {
        cfg_->dark_mode = (s_server.arg("dark") == "1");
        CockpitNvs::save_unit_config(*cfg_);
        s_server.send(200, "application/json", "{\"ok\":true}");
    });

    s_server.on(
        "/update", HTTP_POST,
        []() {
            const bool ok = !Update.hasError();
            s_server.send(ok ? 200 : 500, "text/plain", ok ? "OK" : Update.errorString());
            if (ok) {
                delay(400);
                ESP.restart();
            }
        },
        []() {
            HTTPUpload& upload = s_server.upload();
            if (upload.status == UPLOAD_FILE_START) {
                Update.begin(UPDATE_SIZE_UNKNOWN);
            } else if (upload.status == UPLOAD_FILE_WRITE) {
                if (!Update.hasError()) {
                    Update.write(upload.buf, upload.currentSize);
                }
            } else if (upload.status == UPLOAD_FILE_END) {
                Update.end(true);
            }
        }
    );
}
