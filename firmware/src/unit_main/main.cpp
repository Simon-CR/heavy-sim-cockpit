#include <Arduino.h>
#include <esp_sleep.h>
#include <string.h>

#include "cockpit_pins.h"
#include "cockpit_protocol.h"
#include "axis_shaping.h"
#include "input_logic.h"
#include "common/pairing_nvs.h"
#include "common/status_led.h"
#include "mt6701_driver.h"
#include "pcf8574_driver.h"
#include "ec11_encoder.h"
#include "battery_monitor.h"
#include "transport_manager.h"
#include "web_configurator.h"

#ifndef UNIT_ROLE
#define UNIT_ROLE UNIT_ID_LEFT
#endif

namespace {

UnitConfig_t       s_cfg;
Mt6701Driver       s_mt6701;
Pcf8574Driver      s_pcf;
Ec11Encoder        s_enc1;
Ec11Encoder        s_enc2;
BatteryMonitor     s_batt;
PulseToggleEngine  s_pulse_engine(50, 15);
TransportManager   s_tx;
WebConfigurator    s_web;
StatusLed          s_led(CockpitPins::STATUS_LED, true);

LiveTelemetry_t    s_live = {};
int16_t            s_prev_axes[4] = {};
uint32_t           s_prev_buttons = 0;
uint32_t           s_last_activity_ms = 0;
bool               s_nvs_save_pending = false;
uint32_t           s_nvs_save_at_ms = 0;
uint32_t           s_profile_flash_until_ms = 0;

void schedule_nvs_save(uint32_t now_ms) {
    s_nvs_save_pending = true;
    s_nvs_save_at_ms   = now_ms + 2000U;
}

#ifndef COCKPIT_HUB_BUILD
void enter_deep_sleep() {
    s_led.set_pattern(LED_OFF);
    s_led.update(millis() + 100U);
    // Wake up on Config/OTA button press (GPIO21 active-low)
    esp_sleep_enable_ext0_wakeup((gpio_num_t)CockpitPins::CONFIG_BTN, 0);
    esp_deep_sleep_start();
}
#endif

void handle_config_button(uint32_t now_ms) {
    static bool     was_down   = false;
    static uint32_t down_ms    = 0;
    static bool     long_fired = false;

    const bool is_down = (digitalRead(CockpitPins::CONFIG_BTN) == LOW);
    if (is_down && !was_down) {
        was_down   = true;
        down_ms    = now_ms;
        long_fired = false;
    } else if (is_down && was_down) {
        if (!long_fired && (now_ms - down_ms) >= 2500U) {
            long_fired = true;
            s_tx.trigger_pairing(60000U);
            s_led.set_pattern(LED_PAIRING);
            s_led.update(now_ms + 50U);
        }
    } else if (!is_down && was_down) {
        was_down = false;
        if (!long_fired && (now_ms - down_ms) >= 40U) {
            if (s_web.is_active()) {
                s_web.stop();
                Serial.println("[CFG] Web Configurator stopped.");
            } else {
                s_web.start("Config Button Click");
                Serial.println("[CFG] Web Configurator started -> AP 'HeavySim-Setup' (http://heavysim.local)");
            }
        }
    }
}

void sample_inputs(uint32_t now_ms) {
    bool any_mag_warn = false;

    if (UNIT_ROLE == UNIT_ID_CONSOLE) {
        // 3x analog levers (GPIO2, GPIO5, GPIO4)
        const int8_t pot_pins[3] = {
            CockpitPins::CONSOLE_POT1,
            CockpitPins::CONSOLE_POT2,
            CockpitPins::CONSOLE_POT3
        };
        for (uint8_t i = 0; i < 3; ++i) {
            s_live.raw_axes[i] = analogRead(pot_pins[i]);
            s_live.shaped_axes[i] = shape_axis(s_live.raw_axes[i], s_cfg.axes[i]);
            s_live.mag_warn[i] = false;
            s_live.mag_pct[i]  = 100;
            s_live.mag_text[i] = "Potentiometer OK";
        }
        s_live.raw_axes[3]    = 0;
        s_live.shaped_axes[3] = 0;
        s_live.mag_warn[3]    = false;
        s_live.mag_pct[3]     = 100;
        s_live.mag_text[3]    = "Unused";

        // 2x PCF8574 expanders (0x20 + 0x21) -> bits 0..10 physical switches via Pulse-on-Toggle
        const uint8_t bank0 = s_pcf.read_active_low(CockpitPins::PCF_ADDR_PRIMARY);
        const uint8_t bank1 = s_pcf.read_active_low(CockpitPins::PCF_ADDR_SECONDARY);
        const uint16_t raw_sw = (uint16_t)(((uint16_t)bank0 | ((uint16_t)bank1 << 8)) & 0x07FFU);

        s_pulse_engine.set_pulse_mask(s_cfg.pulse_mask);
        s_pulse_engine.set_pulse_duration_ms(s_cfg.pulse_duration_ms);
        const uint16_t sw_buttons = (uint16_t)(s_pulse_engine.update(raw_sw, now_ms) & 0x07FFU);

        // 2x EC11 encoders: Enc1 -> bits 11..13, Enc2 -> bits 14..16
        const uint8_t e1 = s_enc1.update(now_ms);
        const uint8_t e2 = s_enc2.update(now_ms);
        const uint32_t local_btns = (uint32_t)sw_buttons | ((uint32_t)e1 << 11) | ((uint32_t)e2 << 14);
        s_live.buttons = local_btns | ((s_tx.get_virtual_buttons() & 0x0FFFUL) << 17);
    } else {
        // Left or Right Excavator Stick: 4x MT6701 + PCF8574 0x20 w/ Pinky Shift
        static uint8_t bad_streak[4] = {};
        for (uint8_t i = 0; i < 4; ++i) {
            const Mt6701Reading_t rd = s_mt6701.read_channel(i);
            if (rd.ok) {
                bad_streak[i]         = 0;
                s_live.raw_axes[i]    = (int32_t)rd.angle14;
                s_live.mag_warn[i]    = rd.mag_warn;
                s_live.mag_pct[i]     = rd.field_health_pct;
                s_live.mag_text[i]    = rd.status_text;
                s_live.shaped_axes[i] = shape_axis(s_live.raw_axes[i], s_cfg.axes[i]);
            } else {
                if (bad_streak[i] < 255U) {
                    bad_streak[i]++;
                }
                if (bad_streak[i] > 5U) {
                    s_live.raw_axes[i]    = (int32_t)rd.angle14;
                    s_live.mag_warn[i]    = rd.mag_warn;
                    s_live.mag_pct[i]     = rd.field_health_pct;
                    s_live.mag_text[i]    = rd.status_text;
                    s_live.shaped_axes[i] = 0;
                }
            }
            if (s_live.mag_warn[i]) {
                any_mag_warn = true;
            }
        }

        const uint8_t grip_raw = s_pcf.read_active_low(CockpitPins::PCF_ADDR_PRIMARY);
        // Bits 0..3 = 3 thumb buttons + index trigger; bit 4 = pinky shift (doubles to bits 4..7)
        s_live.buttons = apply_pinky_shift(grip_raw, 4, 4);
    }

    (void)any_mag_warn;
    if (s_web.is_calibrating()) {
        s_web.feed_calibration(s_live.raw_axes);
    }
}

bool detect_motion(uint32_t now_ms) {
    bool moved = (s_live.buttons != s_prev_buttons);
    for (int i = 0; i < 4; ++i) {
        if (abs((int)s_live.shaped_axes[i] - (int)s_prev_axes[i]) > 180) {
            moved = true;
        }
    }
    if (moved) {
        memcpy(s_prev_axes, s_live.shaped_axes, sizeof(s_prev_axes));
        s_prev_buttons     = s_live.buttons;
        s_last_activity_ms = now_ms;
    }
    return moved || ((now_ms - s_last_activity_ms) < 500U);
}

}  // namespace

void setup() {
    pinMode(CockpitPins::CONFIG_BTN, INPUT_PULLUP);
    s_led.begin();

    CockpitNvs::load_unit_config(UNIT_ROLE, s_cfg);
    s_batt.begin(CockpitPins::BATT_ADC);
    s_pcf.begin(CockpitPins::I2C_SDA, CockpitPins::I2C_SCL);

    if (UNIT_ROLE == UNIT_ID_CONSOLE) {
        analogReadResolution(12);
        analogSetPinAttenuation(CockpitPins::CONSOLE_POT1, ADC_11db);
        analogSetPinAttenuation(CockpitPins::CONSOLE_POT2, ADC_11db);
        analogSetPinAttenuation(CockpitPins::CONSOLE_POT3, ADC_11db);
        s_enc1.begin(CockpitPins::ENC1_A, CockpitPins::ENC1_B, CockpitPins::ENC1_SW);
        s_enc2.begin(CockpitPins::ENC2_A, CockpitPins::ENC2_B, CockpitPins::ENC2_SW);
        s_pulse_engine.set_pulse_mask(s_cfg.pulse_mask);
        s_pulse_engine.set_pulse_duration_ms(s_cfg.pulse_duration_ms);
    } else {
        const int8_t cs[4] = {
            CockpitPins::CS_X,
            CockpitPins::CS_Y,
            CockpitPins::CS_R1,
            CockpitPins::CS_R2
        };
        s_mt6701.begin(CockpitPins::MT_SCK, CockpitPins::MT_MISO, cs);
    }

    s_tx.begin(UNIT_ROLE, &s_cfg);
    s_web.begin(UNIT_ROLE, &s_cfg, &s_tx);

    // Boot-hold Config/OTA or button combo -> start Wi-Fi Web Configurator immediately
    const bool cfg_btn_down = (digitalRead(CockpitPins::CONFIG_BTN) == LOW);
    bool pcf_ok = false;
    const uint8_t sw0 = s_pcf.read_active_low(CockpitPins::PCF_ADDR_PRIMARY, &pcf_ok);
    const BootWebTrigger_t boot_trig = detect_boot_web_trigger(UNIT_ROLE, cfg_btn_down, pcf_ok, sw0);
    if (boot_trig != BOOT_WEB_NONE) {
        const char* reason = boot_web_trigger_label(boot_trig);
        s_led.set_pattern(LED_CONFIG_AP);
        s_led.update(millis() + 50U);
        s_web.start(reason);
        Serial.printf("[BOOT] Setup mode active (%s) -> AP 'HeavySim-Setup' (http://heavysim.local)\n", reason);
    }

    s_last_activity_ms = millis();
}

void loop() {
    static uint32_t last_loop_ms = 0;
    const uint32_t now_ms = millis();

    // 250 Hz (4 ms) pacing
    if ((uint32_t)(now_ms - last_loop_ms) < 4U) {
        if (s_web.is_active()) {
            s_web.handle_client(s_live);
        }
        delay(1);
        return;
    }
    last_loop_ms = now_ms;

    handle_config_button(now_ms);
#ifdef COCKPIT_HUB_BUILD
    s_live.batt_mv  = 0;
    s_live.batt_pct = 100;
    s_live.usb_pwr  = true;
#else
    s_batt.update(now_ms);
    s_live.batt_mv  = s_batt.voltage_mv();
    s_live.batt_pct = s_batt.percent();
    const bool ext_5v_rail = is_usb_rail_mv(s_batt.voltage_mv());
    s_live.usb_pwr  = s_tx.is_usb_mounted() || ext_5v_rail;
#endif

    {
        const int8_t pending_prof = s_tx.consume_pending_profile();
        if (pending_prof >= 0 && pending_prof < VEHICLE_PROFILE_COUNT) {
            const uint8_t p = (uint8_t)pending_prof;
            if (p != s_cfg.active_profile) {
                s_cfg.active_profile = p;
                apply_vehicle_profile(s_cfg.axes, s_cfg.profiles[p]);
                schedule_nvs_save(now_ms);
            }
            s_profile_flash_until_ms = now_ms + 300U;
        }
    }

    sample_inputs(now_ms);
    const bool active_motion = detect_motion(now_ms);

    bool any_mag_warn = false;
    if (UNIT_ROLE != UNIT_ID_CONSOLE) {
        for (int i = 0; i < 4; ++i) {
            if (s_live.mag_warn[i]) any_mag_warn = true;
        }
    }

    s_tx.send_state(s_live.shaped_axes, s_live.buttons,
                    s_live.batt_mv, s_live.batt_pct,
                    any_mag_warn, active_motion, now_ms);

    if (s_web.is_active()) {
        s_web.handle_client(s_live);
    }

    if (s_nvs_save_pending && (int32_t)(now_ms - s_nvs_save_at_ms) >= 0) {
        s_nvs_save_pending = false;
        CockpitNvs::save_unit_config(s_cfg);
    }

    if (s_profile_flash_until_ms != 0U && (int32_t)(s_profile_flash_until_ms - now_ms) <= 0) {
        s_profile_flash_until_ms = 0U;
    }

    // Status LED feedback
    if (s_profile_flash_until_ms != 0U) {
        s_led.set_pattern(LED_PROFILE_FLASH);
    } else if (s_tx.is_pairing()) {
        s_led.set_pattern(LED_PAIRING);
    } else if (s_web.is_active()) {
        s_led.set_pattern(LED_CONFIG_AP);
#ifdef COCKPIT_HUB_BUILD
    } else if (s_tx.has_any_mag_warn()) {
        s_led.set_pattern(LED_WARN_MAG);
    } else if (s_tx.has_any_unit_online()) {
        s_led.set_pattern(LED_CONNECTED);
    } else if (s_tx.is_usb_mounted()) {
        s_led.set_pattern(LED_USB_WIRED);
    } else {
        s_led.set_pattern(LED_SEARCHING);
    }
#else
    } else if (any_mag_warn) {
        s_led.set_pattern(LED_WARN_MAG);
    } else if (s_tx.active_transport() == ACTIVE_TX_USB) {
        s_led.set_pattern(LED_USB_WIRED);
    } else if (s_tx.active_transport() == ACTIVE_TX_BLE) {
        s_led.set_pattern(LED_BLE_MODE);
    } else {
        s_led.set_pattern(LED_CONNECTED);
    }
#endif
    s_led.update(now_ms);

#ifndef COCKPIT_HUB_BUILD
    // Idle deep sleep (only on battery, not in Web Config mode or USB wired)
    if (!s_live.usb_pwr && !s_web.is_active() && s_cfg.sleep_timeout_min > 0) {
        const uint32_t timeout_ms = (uint32_t)s_cfg.sleep_timeout_min * 60000UL;
        if ((uint32_t)(now_ms - s_last_activity_ms) >= timeout_ms) {
            enter_deep_sleep();
        }
    }
#endif
}
