#include <unity.h>
#include <stddef.h>
#include <string.h>

#include "cockpit_protocol.h"
#include "axis_shaping.h"
#include "input_logic.h"
#include "hid_descriptors.h"

void setUp(void) {}
void tearDown(void) {}

// ---------------------------------------------------------------------------
// 1. CRC-16/CCITT-FALSE & Packet Packing Tests
// ---------------------------------------------------------------------------
void test_crc16_ccitt_false_standard_vector(void) {
    const uint8_t data[] = {'1', '2', '3', '4', '5', '6', '7', '8', '9'};
    TEST_ASSERT_EQUAL_HEX16(0x29B1U, cockpit_crc16_ccitt_false(data, sizeof(data)));
}

void test_packet_pack_and_validate(void) {
    CockpitPacket_t pkt;
    memset(&pkt, 0, sizeof(pkt));
    pkt.unit_id  = UNIT_ID_LEFT;
    pkt.seq      = 42;
    pkt.axes[0]  = -32767;
    pkt.axes[1]  = 16384;
    pkt.axes[2]  = 0;
    pkt.axes[3]  = 32767;
    pkt.buttons  = 0xA5A50003UL;
    pkt.batt_mv  = 3950;
    pkt.batt_pct = 72;
    pkt.flags    = PKT_FLAG_MAG_WARN;

    cockpit_packet_finalize(&pkt);

    TEST_ASSERT_EQUAL_UINT8(COCKPIT_PKT_MAGIC, pkt.magic);
    TEST_ASSERT_EQUAL_UINT8(COCKPIT_PKT_VERSION, pkt.version);
    TEST_ASSERT_TRUE(cockpit_packet_validate((const uint8_t*)&pkt, sizeof(pkt)));

    // Corrupt 1 byte -> must fail CRC
    uint8_t raw[sizeof(CockpitPacket_t)];
    memcpy(raw, &pkt, sizeof(raw));
    raw[6] ^= 0x01U;
    TEST_ASSERT_FALSE(cockpit_packet_validate(raw, sizeof(raw)));

    // Wrong length -> must fail
    TEST_ASSERT_FALSE(cockpit_packet_validate((const uint8_t*)&pkt, sizeof(pkt) - 1));

    // Invalid unit_id -> must fail
    pkt.unit_id = 0;
    cockpit_packet_finalize(&pkt);
    TEST_ASSERT_FALSE(cockpit_packet_validate((const uint8_t*)&pkt, sizeof(pkt)));

    pkt.unit_id = UNIT_ID_DISPLAY;
    cockpit_packet_finalize(&pkt);
    TEST_ASSERT_TRUE(cockpit_packet_validate((const uint8_t*)&pkt, sizeof(pkt)));

    pkt.unit_id = UNIT_ID_MAX;
    cockpit_packet_finalize(&pkt);
    TEST_ASSERT_FALSE(cockpit_packet_validate((const uint8_t*)&pkt, sizeof(pkt)));
}

// ---------------------------------------------------------------------------
// 2. MT6701 Wrap-around, Calibration, Deadzone, S-curve, Inversion Tests
// ---------------------------------------------------------------------------
void test_mt6701_unwrap_across_zero_seam(void) {
    // Center near 16383 wrap seam (e.g. 16300), reading at 100 -> +184 counts
    TEST_ASSERT_EQUAL_INT32(184, mt6701_unwrap_delta(100, 16300));
    // Center at 100, reading at 16300 -> -184 counts
    TEST_ASSERT_EQUAL_INT32(-184, mt6701_unwrap_delta(16300, 100));
    // Exact center -> 0
    TEST_ASSERT_EQUAL_INT32(0, mt6701_unwrap_delta(8192, 8192));
}

void test_axis_shaping_center_deadzone_and_endpoints(void) {
    AxisConfig_t cfg = {
        7192,  // raw_min (-1000)
        8192,  // raw_center
        9192,  // raw_max (+1000)
        5,     // 5% deadzone
        0,     // linear (0% expo)
        false, // not inverted
        true,  // centered
        true   // 14-bit angle
    };

    // Inside deadzone (4% of 1000 = 40 counts) -> exact 0
    TEST_ASSERT_EQUAL_INT16(0, shape_axis(8192, cfg));
    TEST_ASSERT_EQUAL_INT16(0, shape_axis(8192 + 40, cfg));
    TEST_ASSERT_EQUAL_INT16(0, shape_axis(8192 - 40, cfg));

    // Endpoints hit full [-32767, +32767]
    TEST_ASSERT_EQUAL_INT16(32767, shape_axis(9192, cfg));
    TEST_ASSERT_EQUAL_INT16(-32767, shape_axis(7192, cfg));

    // Clamped beyond calibrated travel
    TEST_ASSERT_EQUAL_INT16(32767, shape_axis(10500, cfg));
    TEST_ASSERT_EQUAL_INT16(-32767, shape_axis(6000, cfg));

    // Just outside deadzone starts smoothly near 0 (not jumping to 5%!)
    int16_t edge = shape_axis(8192 + 60, cfg);  // 6% raw -> (0.06 - 0.05)/0.95 = 0.0105 -> ~345
    TEST_ASSERT_TRUE(edge > 200 && edge < 500);
}

void test_axis_shaping_scurve_and_invert(void) {
    AxisConfig_t linear_cfg = {7192, 8192, 9192, 0, 0, false, true, true};
    AxisConfig_t expo_cfg   = {7192, 8192, 9192, 0, 60, false, true, true};
    AxisConfig_t inv_cfg    = {7192, 8192, 9192, 0, 0, true, true, true};

    // At 50% deflection: linear = 16384; 60% cubic expo = 0.4*0.5 + 0.6*0.125 = 0.275 -> ~9011
    int16_t lin = shape_axis(8192 + 500, linear_cfg);
    int16_t exp = shape_axis(8192 + 500, expo_cfg);
    TEST_ASSERT_INT16_WITHIN(5, 16384, lin);
    TEST_ASSERT_INT16_WITHIN(20, 9011, exp);
    TEST_ASSERT_TRUE(exp < lin);

    // Inverted
    TEST_ASSERT_INT16_WITHIN(5, -16384, shape_axis(8192 + 500, inv_cfg));
}

void test_console_non_centered_lever_scaling(void) {
    AxisConfig_t lever = {100, 2000, 3900, 2, 0, false, false, false};
    TEST_ASSERT_EQUAL_INT16(-32767, shape_axis(100, lever));
    TEST_ASSERT_EQUAL_INT16(-32767, shape_axis(120, lever));  // inside bottom 2% endstop margin
    TEST_ASSERT_INT16_WITHIN(10, 0, shape_axis(2000, lever));
    TEST_ASSERT_EQUAL_INT16(32767, shape_axis(3900, lever));
}

// ---------------------------------------------------------------------------
// 3. Pinky Shift Layer Tests
// ---------------------------------------------------------------------------
void test_pinky_shift_layer(void) {
    // Unshifted: buttons 0..3 -> bits 0..3
    TEST_ASSERT_EQUAL_HEX32(0x00000005UL, apply_pinky_shift(0x05U, 4, 4));

    // Pinky (bit 4) held: buttons 0..3 -> bits 4..7, lower bits cleared
    TEST_ASSERT_EQUAL_HEX32(0x00000050UL, apply_pinky_shift(0x15U, 4, 4));

    // Pinky held alone without action buttons -> 0
    TEST_ASSERT_EQUAL_HEX32(0x00000000UL, apply_pinky_shift(0x10U, 4, 4));

    // Releasing pinky while holding action button immediately drops shifted bit
    TEST_ASSERT_EQUAL_HEX32(0x00000002UL, apply_pinky_shift(0x02U, 4, 4));
}

// ---------------------------------------------------------------------------
// 4. Pulse-on-Toggle Engine Tests
// ---------------------------------------------------------------------------
void test_pulse_on_toggle_latching_and_pulsed(void) {
    PulseToggleEngine eng(50, 15);
    // Switches 0..3 are pulsed (0x000F), switches 4..7 are latching pass-through
    eng.set_pulse_mask(0x000FU);

    // Boot state: switch 0 already ON, switch 4 already ON
    // Seed must NOT fire spurious pulse on switch 0, while latching switch 4 stays ON.
    uint16_t out = eng.update(0x0011U, 100);
    TEST_ASSERT_EQUAL_HEX16(0x0010U, out);

    // Flip pulsed switch 1 ON at t=200 (must wait 15 ms debounce)
    TEST_ASSERT_EQUAL_HEX16(0x0010U, eng.update(0x0013U, 200));
    TEST_ASSERT_EQUAL_HEX16(0x0010U, eng.update(0x0013U, 210));  // < 15 ms

    // Bounce back off at t=212 -> debounce resets, no pulse
    TEST_ASSERT_EQUAL_HEX16(0x0010U, eng.update(0x0011U, 212));

    // Stable flip ON at t=220..235 -> pulse starts at t=235 for 50 ms (until t=285)
    TEST_ASSERT_EQUAL_HEX16(0x0010U, eng.update(0x0013U, 220));
    TEST_ASSERT_EQUAL_HEX16(0x0012U, eng.update(0x0013U, 235));  // Pulse active!
    TEST_ASSERT_EQUAL_HEX16(0x0012U, eng.update(0x0013U, 284));  // Still active at +49 ms
    TEST_ASSERT_EQUAL_HEX16(0x0010U, eng.update(0x0013U, 285));  // Expired at +50 ms!

    // Now flip pulsed switch 1 OFF at t=400 -> must also emit 50 ms pulse on falling edge!
    TEST_ASSERT_EQUAL_HEX16(0x0010U, eng.update(0x0011U, 400));
    TEST_ASSERT_EQUAL_HEX16(0x0012U, eng.update(0x0011U, 415));  // Falling-edge pulse active!
    TEST_ASSERT_EQUAL_HEX16(0x0010U, eng.update(0x0011U, 465));  // Expired!
}

// ---------------------------------------------------------------------------
// 5. Dongle 300 ms Failsafe Watchdog Tests
// ---------------------------------------------------------------------------
void test_dongle_300ms_failsafe_watchdog(void) {
    DongleWatchdog wd(300);

    CockpitPacket_t pkt;
    memset(&pkt, 0, sizeof(pkt));
    pkt.unit_id = UNIT_ID_LEFT;
    pkt.axes[0] = 25000;
    pkt.axes[1] = -18000;
    pkt.buttons = 0x0000000FUL;
    cockpit_packet_finalize(&pkt);

    wd.on_packet(pkt, 1000);
    TEST_ASSERT_TRUE(wd.unit(UNIT_ID_LEFT).online);
    TEST_ASSERT_EQUAL_INT16(25000, wd.unit(UNIT_ID_LEFT).axes[0]);
    TEST_ASSERT_EQUAL_HEX32(0x0000000FUL, wd.unit(UNIT_ID_LEFT).buttons);
    TEST_ASSERT_TRUE(wd.consume_dirty(UNIT_ID_LEFT));

    // At 300 ms elapsed (t=1300): still alive (strictly > 300 ms trips watchdog)
    TEST_ASSERT_EQUAL_UINT8(0, wd.tick(1300));
    TEST_ASSERT_TRUE(wd.unit(UNIT_ID_LEFT).online);

    // At 301 ms elapsed (t=1301): failsafe trips! Axes centered to 0, buttons cleared to 0, marked dirty.
    uint8_t tripped = wd.tick(1301);
    TEST_ASSERT_EQUAL_UINT8(1U << 0, tripped);
    TEST_ASSERT_FALSE(wd.unit(UNIT_ID_LEFT).online);
    TEST_ASSERT_EQUAL_INT16(0, wd.unit(UNIT_ID_LEFT).axes[0]);
    TEST_ASSERT_EQUAL_INT16(0, wd.unit(UNIT_ID_LEFT).axes[1]);
    TEST_ASSERT_EQUAL_HEX32(0, wd.unit(UNIT_ID_LEFT).buttons);
    TEST_ASSERT_TRUE(wd.consume_dirty(UNIT_ID_LEFT));

    // Subsequent tick does not re-trip
    TEST_ASSERT_EQUAL_UINT8(0, wd.tick(2000));
}

// ---------------------------------------------------------------------------
// 6. Battery mV to Percentage Curve Tests
// ---------------------------------------------------------------------------
void test_battery_mv_to_pct_curve(void) {
    TEST_ASSERT_EQUAL_UINT8(100, battery_mv_to_pct(4200));
    TEST_ASSERT_EQUAL_UINT8(100, battery_mv_to_pct(4300));
    TEST_ASSERT_EQUAL_UINT8(60,  battery_mv_to_pct(3850));
    TEST_ASSERT_EQUAL_UINT8(35,  battery_mv_to_pct(3700));
    TEST_ASSERT_EQUAL_UINT8(0,   battery_mv_to_pct(3000));
    // Test battery curve
    TEST_ASSERT_EQUAL_UINT8(0,   battery_mv_to_pct(2500));
}

// ---------------------------------------------------------------------------
// 7. 3-Vehicle Mode Flags, Telemetry Packet & Profile Shaping Tests
// ---------------------------------------------------------------------------
void test_profile_flag_pack_and_unpack(void) {
    for (uint8_t p = 0; p < VEHICLE_PROFILE_COUNT; ++p) {
        const uint8_t packed = cockpit_flags_pack_profile(p);
        const uint8_t flags = (uint8_t)(PKT_FLAG_MAG_WARN | PKT_FLAG_USB_PWR | PKT_FLAG_PROFILE_CMD | packed);
        TEST_ASSERT_EQUAL_UINT8(p, cockpit_flags_unpack_profile(flags));
        TEST_ASSERT_TRUE((flags & PKT_FLAG_PROFILE_CMD) != 0U);
        TEST_ASSERT_TRUE((flags & PKT_FLAG_MAG_WARN) != 0U);
        TEST_ASSERT_TRUE((flags & PKT_FLAG_USB_PWR) != 0U);
        TEST_ASSERT_FALSE((flags & PKT_FLAG_PAIRING) != 0U);
    }

    CockpitPacket_t pkt;
    memset(&pkt, 0, sizeof(pkt));
    pkt.unit_id = UNIT_ID_CONSOLE;
    pkt.flags   = (uint8_t)(PKT_FLAG_PROFILE_CMD | cockpit_flags_pack_profile(VEHICLE_LOADER));
    cockpit_packet_finalize(&pkt);
    TEST_ASSERT_EQUAL_UINT32(22, (uint32_t)sizeof(CockpitPacket_t));
    TEST_ASSERT_TRUE(cockpit_packet_validate((const uint8_t*)&pkt, sizeof(pkt)));
    TEST_ASSERT_EQUAL_UINT8(VEHICLE_LOADER, cockpit_flags_unpack_profile(pkt.flags));
}

void test_telemetry_packet_pack_and_validate(void) {
    TEST_ASSERT_EQUAL_UINT32(19, (uint32_t)sizeof(CockpitTelemetryPacket_t));

    TEST_ASSERT_EQUAL_UINT8(0,   cockpit_axis_to_pct(-32767));
    TEST_ASSERT_EQUAL_UINT8(50,  cockpit_axis_to_pct(0));
    TEST_ASSERT_EQUAL_UINT8(100, cockpit_axis_to_pct(32767));

    CockpitTelemetryPacket_t tel;
    memset(&tel, 0, sizeof(tel));
    tel.active_profile = VEHICLE_LOADER;
    tel.status_flags   = (uint8_t)(TEL_FLAG_LEFT_ONLINE | TEL_FLAG_RIGHT_ONLINE | TEL_FLAG_GAME_TEL_ACTIVE);
    tel.left_batt_pct  = 88;
    tel.right_batt_pct = 64;
    tel.lever_pct[0]   = 15;
    tel.lever_pct[1]   = 50;
    tel.lever_pct[2]   = 92;
    tel.fuel_pct       = 75;
    tel.gear           = -1;
    tel.speed_x10      = 142;
    tel.rpm            = 1950;
    tel.temp_c         = 84;
    cockpit_telemetry_finalize(&tel);

    TEST_ASSERT_EQUAL_HEX8(COCKPIT_TEL_MAGIC, tel.magic);
    TEST_ASSERT_EQUAL_HEX8(COCKPIT_TEL_VERSION, tel.version);
    TEST_ASSERT_TRUE(cockpit_telemetry_validate((const uint8_t*)&tel, sizeof(tel)));
    TEST_ASSERT_EQUAL_UINT8(15, tel.lever_pct[0]);
    TEST_ASSERT_EQUAL_UINT8(50, tel.lever_pct[1]);
    TEST_ASSERT_EQUAL_UINT8(92, tel.lever_pct[2]);

    // Corrupt payload -> CRC check must fail
    uint8_t raw[sizeof(CockpitTelemetryPacket_t)];
    memcpy(raw, &tel, sizeof(raw));
    raw[8] ^= 0x04U;
    TEST_ASSERT_FALSE(cockpit_telemetry_validate(raw, sizeof(raw)));

    // Wrong length -> must fail
    TEST_ASSERT_FALSE(cockpit_telemetry_validate((const uint8_t*)&tel, sizeof(tel) - 1));
    TEST_ASSERT_FALSE(cockpit_telemetry_validate((const uint8_t*)&tel, sizeof(tel) + 1));

    // Wrong magic/version -> must fail even with recomputed CRC
    CockpitTelemetryPacket_t bad = tel;
    bad.magic = 0xA5U;
    bad.crc16 = cockpit_crc16_ccitt_false((const uint8_t*)&bad, offsetof(CockpitTelemetryPacket_t, crc16));
    TEST_ASSERT_FALSE(cockpit_telemetry_validate((const uint8_t*)&bad, sizeof(bad)));

    bad = tel;
    bad.version = 0x02U;
    bad.crc16 = cockpit_crc16_ccitt_false((const uint8_t*)&bad, offsetof(CockpitTelemetryPacket_t, crc16));
    TEST_ASSERT_FALSE(cockpit_telemetry_validate((const uint8_t*)&bad, sizeof(bad)));
}

void test_display_unit_300ms_watchdog(void) {
    DongleWatchdog wd(300);

    CockpitPacket_t pkt;
    memset(&pkt, 0, sizeof(pkt));
    pkt.unit_id = UNIT_ID_DISPLAY;
    pkt.buttons = 0x00000A55UL;
    cockpit_packet_finalize(&pkt);

    wd.on_packet(pkt, 2000);
    TEST_ASSERT_TRUE(wd.unit(UNIT_ID_DISPLAY).online);
    TEST_ASSERT_EQUAL_HEX32(0x00000A55UL, wd.unit(UNIT_ID_DISPLAY).buttons);
    TEST_ASSERT_TRUE(wd.consume_dirty(UNIT_ID_DISPLAY));

    // At 301 ms stale: virtual buttons clear to 0
    uint8_t tripped = wd.tick(2301);
    TEST_ASSERT_EQUAL_UINT8(1U << 3, tripped);
    TEST_ASSERT_FALSE(wd.unit(UNIT_ID_DISPLAY).online);
    TEST_ASSERT_EQUAL_HEX32(0UL, wd.unit(UNIT_ID_DISPLAY).buttons);
    TEST_ASSERT_TRUE(wd.consume_dirty(UNIT_ID_DISPLAY));
}

void test_init_default_vehicle_profiles_all_units(void) {
    AxisShapingProfile_t left_p[3];
    AxisShapingProfile_t right_p[3];
    AxisShapingProfile_t con_p[3];
    init_default_vehicle_profiles(UNIT_ID_LEFT, left_p);
    init_default_vehicle_profiles(UNIT_ID_RIGHT, right_p);
    init_default_vehicle_profiles(UNIT_ID_CONSOLE, con_p);

    // Excavator (0)
    TEST_ASSERT_EQUAL_UINT8(3,  left_p[VEHICLE_EXCAVATOR].deadzone_pct[0]);
    TEST_ASSERT_EQUAL_UINT8(25, left_p[VEHICLE_EXCAVATOR].expo_pct[0]);
    TEST_ASSERT_EQUAL_UINT8(3,  left_p[VEHICLE_EXCAVATOR].deadzone_pct[2]);
    TEST_ASSERT_EQUAL_UINT8(35, left_p[VEHICLE_EXCAVATOR].expo_pct[2]);
    TEST_ASSERT_EQUAL_UINT8(25, right_p[VEHICLE_EXCAVATOR].expo_pct[1]);
    TEST_ASSERT_EQUAL_UINT8(35, right_p[VEHICLE_EXCAVATOR].expo_pct[3]);

    // Bulldozer (1)
    TEST_ASSERT_EQUAL_UINT8(4,  left_p[VEHICLE_DOZER].deadzone_pct[0]);
    TEST_ASSERT_EQUAL_UINT8(10, left_p[VEHICLE_DOZER].expo_pct[0]);
    TEST_ASSERT_EQUAL_UINT8(3,  left_p[VEHICLE_DOZER].deadzone_pct[2]);
    TEST_ASSERT_EQUAL_UINT8(20, left_p[VEHICLE_DOZER].expo_pct[2]);
    TEST_ASSERT_EQUAL_UINT8(2,  right_p[VEHICLE_DOZER].deadzone_pct[0]);
    TEST_ASSERT_EQUAL_UINT8(30, right_p[VEHICLE_DOZER].expo_pct[0]);
    TEST_ASSERT_EQUAL_UINT8(3,  right_p[VEHICLE_DOZER].deadzone_pct[3]);
    TEST_ASSERT_EQUAL_UINT8(20, right_p[VEHICLE_DOZER].expo_pct[3]);

    // Wheel Loader (2)
    TEST_ASSERT_EQUAL_UINT8(3,  left_p[VEHICLE_LOADER].deadzone_pct[0]);
    TEST_ASSERT_EQUAL_UINT8(45, left_p[VEHICLE_LOADER].expo_pct[0]);
    TEST_ASSERT_EQUAL_UINT8(4,  left_p[VEHICLE_LOADER].deadzone_pct[1]);
    TEST_ASSERT_EQUAL_UINT8(15, left_p[VEHICLE_LOADER].expo_pct[1]);
    TEST_ASSERT_EQUAL_UINT8(3,  left_p[VEHICLE_LOADER].deadzone_pct[2]);
    TEST_ASSERT_EQUAL_UINT8(25, left_p[VEHICLE_LOADER].expo_pct[2]);
    TEST_ASSERT_EQUAL_UINT8(3,  right_p[VEHICLE_LOADER].deadzone_pct[0]);
    TEST_ASSERT_EQUAL_UINT8(25, right_p[VEHICLE_LOADER].expo_pct[0]);

    // Console (3)
    for (int p = 0; p < VEHICLE_PROFILE_COUNT; ++p) {
        for (int i = 0; i < 3; ++i) {
            TEST_ASSERT_EQUAL_UINT8(2, con_p[p].deadzone_pct[i]);
            TEST_ASSERT_EQUAL_UINT8(0, con_p[p].expo_pct[i]);
            TEST_ASSERT_FALSE(con_p[p].inverted[i]);
        }
    }
}

void test_apply_vehicle_profile_preserves_calibration(void) {
    AxisConfig_t axes[4];
    init_default_axis_configs(UNIT_ID_LEFT, axes);
    axes[0].raw_min    = 15500;
    axes[0].raw_center = 120;
    axes[0].raw_max    = 1100;
    axes[1].raw_min    = 7000;
    axes[1].raw_center = 8150;
    axes[1].raw_max    = 9300;

    AxisShapingProfile_t profiles[3];
    init_default_vehicle_profiles(UNIT_ID_LEFT, profiles);
    profiles[VEHICLE_LOADER].inverted[1] = true;

    apply_vehicle_profile(axes, profiles[VEHICLE_LOADER]);

    // Calibration bounds must stay completely untouched
    TEST_ASSERT_EQUAL_INT32(15500, axes[0].raw_min);
    TEST_ASSERT_EQUAL_INT32(120,   axes[0].raw_center);
    TEST_ASSERT_EQUAL_INT32(1100,  axes[0].raw_max);
    TEST_ASSERT_TRUE(axes[0].is_centered);
    TEST_ASSERT_TRUE(axes[0].is_14bit_angle);

    TEST_ASSERT_EQUAL_INT32(7000, axes[1].raw_min);
    TEST_ASSERT_EQUAL_INT32(8150, axes[1].raw_center);
    TEST_ASSERT_EQUAL_INT32(9300, axes[1].raw_max);

    // Shaping parameters updated
    TEST_ASSERT_EQUAL_UINT8(3,  axes[0].deadzone_pct);
    TEST_ASSERT_EQUAL_UINT8(45, axes[0].expo_pct);
    TEST_ASSERT_FALSE(axes[0].inverted);
    TEST_ASSERT_EQUAL_UINT8(4,  axes[1].deadzone_pct);
    TEST_ASSERT_EQUAL_UINT8(15, axes[1].expo_pct);
    TEST_ASSERT_TRUE(axes[1].inverted);
}

// ---------------------------------------------------------------------------
// 8. Expanded Vehicle Mode Curves, Asymmetric Travel & Clamping Bounds
// ---------------------------------------------------------------------------
void test_vehicle_mode_switching_shaping_responses(void) {
    AxisConfig_t axes[4];
    init_default_axis_configs(UNIT_ID_LEFT, axes);
    // Custom calibrated gimbal bounds (+/-1000 around 8192)
    axes[0].raw_min    = 7192;
    axes[0].raw_center = 8192;
    axes[0].raw_max    = 9192;

    AxisShapingProfile_t profiles[3];
    init_default_vehicle_profiles(UNIT_ID_LEFT, profiles);

    // Measure 50% stick deflection (8192 + 500) across Excavator -> Dozer -> Wheel Loader -> Excavator
    apply_vehicle_profile(axes, profiles[VEHICLE_EXCAVATOR]);
    const int16_t exc_val = shape_axis(8192 + 500, axes[0]); // dz=3, expo=25

    apply_vehicle_profile(axes, profiles[VEHICLE_DOZER]);
    const int16_t doz_val = shape_axis(8192 + 500, axes[0]); // dz=4, expo=10 (more linear)

    apply_vehicle_profile(axes, profiles[VEHICLE_LOADER]);
    const int16_t ldr_val = shape_axis(8192 + 500, axes[0]); // dz=3, expo=45 (softer near center)

    // Bulldozer (10% expo) > Excavator (25% expo) > Wheel Loader (45% expo) at 50% throw
    TEST_ASSERT_TRUE(doz_val > exc_val);
    TEST_ASSERT_TRUE(exc_val > ldr_val);

    // Switch back to Excavator -> exact same response & calibration preserved
    apply_vehicle_profile(axes, profiles[VEHICLE_EXCAVATOR]);
    TEST_ASSERT_EQUAL_INT16(exc_val, shape_axis(8192 + 500, axes[0]));
    TEST_ASSERT_EQUAL_INT32(7192, axes[0].raw_min);
    TEST_ASSERT_EQUAL_INT32(9192, axes[0].raw_max);
}

void test_asymmetric_travel_and_clamping_bounds(void) {
    // Asymmetric mechanical stops: -600 counts left, +1200 counts right
    AxisConfig_t asym = {8192 - 600, 8192, 8192 + 1200, 0, 0, false, true, true};
    TEST_ASSERT_EQUAL_INT16(-32767, shape_axis(8192 - 600, asym));
    TEST_ASSERT_EQUAL_INT16(32767,  shape_axis(8192 + 1200, asym));
    TEST_ASSERT_INT16_WITHIN(5, -16384, shape_axis(8192 - 300, asym));
    TEST_ASSERT_INT16_WITHIN(5,  16384, shape_axis(8192 + 600, asym));

    // Extreme over-travel clamped to [-32767, +32767]
    TEST_ASSERT_EQUAL_INT16(-32767, shape_axis(8192 - 3000, asym));
    TEST_ASSERT_EQUAL_INT16(32767,  shape_axis(8192 + 3000, asym));

    // Reversed raw_min / raw_max calibration (magnet inverted) handled gracefully
    AxisConfig_t rev_cal = {9192, 8192, 7192, 0, 0, false, true, true};
    TEST_ASSERT_EQUAL_INT16(-32767, shape_axis(7192, rev_cal));
    TEST_ASSERT_EQUAL_INT16(32767,  shape_axis(9192, rev_cal));

    // Deadzone (>25%) and expo (>100%) clamp safely without division-by-zero or overflow
    AxisConfig_t over_param = {7192, 8192, 9192, 80, 200, false, true, true};
    TEST_ASSERT_EQUAL_INT16(0,      shape_axis(8192 + 240, over_param)); // 24% <= clamped 25% DZ
    TEST_ASSERT_EQUAL_INT16(32767,  shape_axis(9192, over_param));
    TEST_ASSERT_EQUAL_INT16(-32767, shape_axis(7192, over_param));

    // Inverted non-centered console lever + out-of-range ADC clamping
    AxisConfig_t inv_lever = {120, 2048, 3975, 2, 0, true, false, false};
    TEST_ASSERT_EQUAL_INT16(32767,  shape_axis(0, inv_lever));
    TEST_ASSERT_EQUAL_INT16(-32767, shape_axis(4095, inv_lever));
}

// ---------------------------------------------------------------------------
// 9. Boot-Hold Setup Trigger Decision Helper Tests
// ---------------------------------------------------------------------------
void test_boot_hold_setup_trigger_decisions(void) {
    // Config/OTA button overrides everything regardless of unit or PCF state
    TEST_ASSERT_EQUAL_UINT8(BOOT_WEB_CONFIG_BTN, detect_boot_web_trigger(UNIT_ID_LEFT, true, false, 0x00));
    TEST_ASSERT_EQUAL_UINT8(BOOT_WEB_CONFIG_BTN, detect_boot_web_trigger(UNIT_ID_CONSOLE, true, true, 0xFF));
    TEST_ASSERT_EQUAL_STRING("Config/OTA Button Hold", boot_web_trigger_label(BOOT_WEB_CONFIG_BTN));

    // Missing PCF8574 must NEVER falsely trigger setup mode even if bits are non-zero
    TEST_ASSERT_EQUAL_UINT8(BOOT_WEB_NONE, detect_boot_web_trigger(UNIT_ID_LEFT, false, false, 0xFF));
    TEST_ASSERT_EQUAL_UINT8(BOOT_WEB_NONE, detect_boot_web_trigger(UNIT_ID_CONSOLE, false, false, 0xFF));

    // Console: bit 1 (Start button) held -> trigger; other bits alone -> no trigger
    TEST_ASSERT_EQUAL_UINT8(BOOT_WEB_NONE, detect_boot_web_trigger(UNIT_ID_CONSOLE, false, true, 0x01));
    TEST_ASSERT_EQUAL_UINT8(BOOT_WEB_CONSOLE_START_HOLD, detect_boot_web_trigger(UNIT_ID_CONSOLE, false, true, 0x02));
    TEST_ASSERT_EQUAL_STRING("Console Start Button Hold", boot_web_trigger_label(BOOT_WEB_CONSOLE_START_HOLD));

    // Left/Right sticks: BOTH Index Trigger (bit 3, 0x08) AND Pinky Shift (bit 4, 0x10) must be held
    TEST_ASSERT_EQUAL_UINT8(BOOT_WEB_NONE, detect_boot_web_trigger(UNIT_ID_LEFT, false, true, 0x08));
    TEST_ASSERT_EQUAL_UINT8(BOOT_WEB_NONE, detect_boot_web_trigger(UNIT_ID_RIGHT, false, true, 0x10));
    TEST_ASSERT_EQUAL_UINT8(BOOT_WEB_STICK_COMBO_HOLD, detect_boot_web_trigger(UNIT_ID_LEFT, false, true, 0x18));
    TEST_ASSERT_EQUAL_UINT8(BOOT_WEB_STICK_COMBO_HOLD, detect_boot_web_trigger(UNIT_ID_RIGHT, false, true, 0x1F));
    TEST_ASSERT_EQUAL_STRING("Normal Boot", boot_web_trigger_label(BOOT_WEB_NONE));
}

// ---------------------------------------------------------------------------
// 10. ESP-NOW Pairing State Machine & Dual-Rig Zero Interference Tests
// ---------------------------------------------------------------------------
void test_espnow_pairing_dual_rig_zero_interference(void) {
    const uint8_t simon_left_mac[6]  = {0xAA, 0x11, 0x22, 0x33, 0x44, 0x01};
    const uint8_t simon_right_mac[6] = {0xAA, 0x11, 0x22, 0x33, 0x44, 0x02};
    const uint8_t simon_disp_mac[6]  = {0xAA, 0x11, 0x22, 0x33, 0x44, 0x04};
    const uint8_t simon_hub_mac[6]   = {0xAA, 0x11, 0x22, 0x33, 0x44, 0x03};

    const uint8_t son_left_mac[6]    = {0xBB, 0x55, 0x66, 0x77, 0x88, 0x01};
    const uint8_t son_right_mac[6]   = {0xBB, 0x55, 0x66, 0x77, 0x88, 0x02};
    const uint8_t son_disp_mac[6]    = {0xBB, 0x55, 0x66, 0x77, 0x88, 0x04};
    const uint8_t son_hub_mac[6]     = {0xBB, 0x55, 0x66, 0x77, 0x88, 0x03};

    // Console Hub rejects external UNIT_ID_CONSOLE wireless packets (console is local)
    HubPairingFilter simon_hub(false);
    DongleWatchdog   simon_wd(300);

    // Start 60s pairing window at t=1000
    simon_hub.start_pairing(1000, 60000);
    TEST_ASSERT_TRUE(simon_hub.is_pairing());
    TEST_ASSERT_EQUAL_UINT32(60000, simon_hub.pairing_remaining_ms(1000));

    HubPairingResult_t r1 = simon_hub.evaluate_rx(UNIT_ID_LEFT, PKT_FLAG_PAIRING, simon_left_mac, 1050);
    TEST_ASSERT_TRUE(r1.accepted && r1.newly_paired && r1.send_pair_ack && !r1.rejected_foreign);

    HubPairingResult_t r2 = simon_hub.evaluate_rx(UNIT_ID_RIGHT, PKT_FLAG_PAIRING, simon_right_mac, 1100);
    TEST_ASSERT_TRUE(r2.accepted && r2.newly_paired && r2.send_pair_ack);

    HubPairingResult_t r4 = simon_hub.evaluate_rx(UNIT_ID_DISPLAY, PKT_FLAG_PAIRING, simon_disp_mac, 1150);
    TEST_ASSERT_TRUE(r4.accepted && r4.newly_paired && r4.send_pair_ack);

    // External UNIT_ID_CONSOLE rejected on Hub
    HubPairingResult_t r3 = simon_hub.evaluate_rx(UNIT_ID_CONSOLE, PKT_FLAG_PAIRING, son_hub_mac, 1200);
    TEST_ASSERT_FALSE(r3.accepted);

    // Close pairing window & verify Son's packets from next rig are strictly rejected
    simon_hub.tick(61000);
    TEST_ASSERT_FALSE(simon_hub.is_pairing());

    // Even if Son sends PKT_FLAG_PAIRING after Simon's window closes, Simon's slots stay locked
    HubPairingResult_t f1 = simon_hub.evaluate_rx(UNIT_ID_LEFT, PKT_FLAG_PAIRING, son_left_mac, 62000);
    TEST_ASSERT_FALSE(f1.accepted);
    TEST_ASSERT_FALSE(f1.newly_paired);
    TEST_ASSERT_FALSE(f1.send_pair_ack);
    TEST_ASSERT_TRUE(f1.rejected_foreign);

    HubPairingResult_t f2 = simon_hub.evaluate_rx(UNIT_ID_RIGHT, 0, son_right_mac, 62010);
    TEST_ASSERT_FALSE(f2.accepted);
    TEST_ASSERT_TRUE(f2.rejected_foreign);

    HubPairingResult_t f4 = simon_hub.evaluate_rx(UNIT_ID_DISPLAY, PKT_FLAG_PROFILE_CMD, son_disp_mac, 62020);
    TEST_ASSERT_FALSE(f4.accepted);
    TEST_ASSERT_TRUE(f4.rejected_foreign);
    TEST_ASSERT_EQUAL_UINT32(3, simon_hub.rejected_foreign_count());

    // Feed Simon's Left Stick packet into watchdog, then spam Son's Left Stick while Simon drops offline
    CockpitPacket_t pkt = {};
    pkt.unit_id = UNIT_ID_LEFT;
    pkt.axes[0] = 28000;
    pkt.buttons = 0x00000005UL;
    cockpit_packet_finalize(&pkt);

    HubPairingResult_t ok_rx = simon_hub.evaluate_rx(pkt.unit_id, pkt.flags, simon_left_mac, 62100);
    TEST_ASSERT_TRUE(ok_rx.accepted);
    simon_wd.on_packet(pkt, 62100);
    TEST_ASSERT_TRUE(simon_wd.unit(UNIT_ID_LEFT).online);

    // At t=62350, Son's stick transmits full deflection -> rejected, MUST NOT refresh watchdog
    CockpitPacket_t son_pkt = {};
    son_pkt.unit_id = UNIT_ID_LEFT;
    son_pkt.axes[0] = -32767;
    son_pkt.buttons = 0xFFFFFFFFUL;
    cockpit_packet_finalize(&son_pkt);
    HubPairingResult_t blocked_rx = simon_hub.evaluate_rx(son_pkt.unit_id, son_pkt.flags, son_left_mac, 62350);
    TEST_ASSERT_FALSE(blocked_rx.accepted);
    if (blocked_rx.accepted) {
        simon_wd.on_packet(son_pkt, 62350);
    }

    // At t=62401 (>300ms since Simon's 62100), Simon's Left Stick trips failsafe and zeroes axes/buttons
    TEST_ASSERT_EQUAL_UINT8(1U << 0, simon_wd.tick(62401));
    TEST_ASSERT_FALSE(simon_wd.unit(UNIT_ID_LEFT).online);
    TEST_ASSERT_EQUAL_INT16(0, simon_wd.unit(UNIT_ID_LEFT).axes[0]);
    TEST_ASSERT_EQUAL_HEX32(0UL, simon_wd.unit(UNIT_ID_LEFT).buttons);

    // Stick-side UnitPairingFilter: pair to Simon's Hub, reject Son's Hub profile commands
    UnitPairingFilter stick_pair;
    stick_pair.start_pairing(1000, 60000);
    UnitPairingResult_t ack = stick_pair.evaluate_rx(UNIT_ID_LEFT, UNIT_ID_LEFT, PKT_FLAG_PAIRING, simon_hub_mac, 1050);
    TEST_ASSERT_TRUE(ack.newly_paired);
    TEST_ASSERT_FALSE(stick_pair.is_pairing());
    TEST_ASSERT_TRUE(stick_pair.has_dongle_mac());

    UnitPairingResult_t foreign_cmd = stick_pair.evaluate_rx(
        UNIT_ID_LEFT, UNIT_ID_LEFT, PKT_FLAG_PROFILE_CMD | cockpit_flags_pack_profile(VEHICLE_DOZER), son_hub_mac, 2000);
    TEST_ASSERT_FALSE(foreign_cmd.accept_profile_cmd);
    TEST_ASSERT_TRUE(foreign_cmd.rejected_foreign);

    UnitPairingResult_t valid_cmd = stick_pair.evaluate_rx(
        UNIT_ID_LEFT, UNIT_ID_LEFT, PKT_FLAG_PROFILE_CMD | cockpit_flags_pack_profile(VEHICLE_LOADER), simon_hub_mac, 2010);
    TEST_ASSERT_TRUE(valid_cmd.accept_profile_cmd);
    TEST_ASSERT_FALSE(valid_cmd.rejected_foreign);
}

// ---------------------------------------------------------------------------
// 11. MT6701 14-Bit Frame Decode, Magnet Health & Wraparound Continuity Tests
// ---------------------------------------------------------------------------
void test_mt6701_frame_decode_and_field_health(void) {
    // All-zero frame (angle14=0, Mg=0, crc=0) is a valid 0-deg sensor reading
    Mt6701Decoded_t r0 = mt6701_decode_frame(0x000000UL);
    TEST_ASSERT_TRUE(r0.ok);
    TEST_ASSERT_FALSE(r0.mag_warn);
    TEST_ASSERT_EQUAL_UINT16(0, r0.angle14);
    TEST_ASSERT_EQUAL_UINT8(100, r0.field_health_pct);

    // Disconnected bus state (MISO floating high)
    Mt6701Decoded_t rf = mt6701_decode_frame(0xFFFFFFUL);
    TEST_ASSERT_FALSE(rf.ok);
    TEST_ASSERT_TRUE(rf.mag_warn);
    TEST_ASSERT_EQUAL_STRING("Not Connected", rf.status_text);

    // Optimal nominal air-gap (status=0x00)
    const uint32_t ok_frame = mt6701_encode_frame(12345, 0x00);
    Mt6701Decoded_t rok = mt6701_decode_frame(ok_frame);
    TEST_ASSERT_TRUE(rok.ok);
    TEST_ASSERT_FALSE(rok.mag_warn);
    TEST_ASSERT_EQUAL_UINT16(12345, rok.angle14);
    TEST_ASSERT_EQUAL_UINT8(100, rok.field_health_pct);

    // Corrupt 1 CRC bit -> SPI CRC Error
    Mt6701Decoded_t rcrc = mt6701_decode_frame(ok_frame ^ 0x01UL);
    TEST_ASSERT_FALSE(rcrc.ok);
    TEST_ASSERT_TRUE(rcrc.mag_warn);
    TEST_ASSERT_EQUAL_STRING("SPI CRC Error", rcrc.status_text);

    Mt6701Decoded_t rcrc0 = mt6701_decode_frame(0x000001UL);
    TEST_ASSERT_FALSE(rcrc0.ok);
    TEST_ASSERT_TRUE(rcrc0.mag_warn);
    TEST_ASSERT_EQUAL_STRING("SPI CRC Error", rcrc0.status_text);

    // Weak field (bit 0 = 0x01)
    Mt6701Decoded_t rlo = mt6701_decode_frame(mt6701_encode_frame(8192, 0x01));
    TEST_ASSERT_TRUE(rlo.ok);
    TEST_ASSERT_TRUE(rlo.mag_warn);
    TEST_ASSERT_EQUAL_UINT8(35, rlo.field_health_pct);

    // Strong field (bit 1 = 0x02)
    Mt6701Decoded_t rhi = mt6701_decode_frame(mt6701_encode_frame(8192, 0x02));
    TEST_ASSERT_TRUE(rhi.ok);
    TEST_ASSERT_TRUE(rhi.mag_warn);
    TEST_ASSERT_EQUAL_UINT8(55, rhi.field_health_pct);

    // Magnet loss (bit 3 = 0x08) takes precedence
    Mt6701Decoded_t rloss = mt6701_decode_frame(mt6701_encode_frame(4096, 0x0B));
    TEST_ASSERT_TRUE(rloss.ok);
    TEST_ASSERT_TRUE(rloss.mag_warn);
    TEST_ASSERT_EQUAL_UINT8(0, rloss.field_health_pct);
    TEST_ASSERT_EQUAL_STRING("No Magnet Detected", rloss.status_text);
}

void test_mt6701_angle_wraparound_continuity(void) {
    // Center at 100, min at 15574 (-910), max at 1010 (+910) -> crosses 16383/0 seam
    AxisConfig_t seam_cfg = {15574, 100, 1010, 0, 25, false, true, true};

    int16_t prev = shape_axis(15800, seam_cfg);
    for (int32_t step = 15801; step <= 16383 + 700; step += 23) {
        const uint16_t raw14 = (uint16_t)(step & 0x3FFF);
        const int16_t cur = shape_axis(raw14, seam_cfg);
        TEST_ASSERT_TRUE(cur >= prev); // Strictly non-decreasing across 16383 -> 0 wrap!
        prev = cur;
    }

    // Specific continuity across the exact boundary 16383 -> 0
    const int16_t at_max14 = shape_axis(16383, seam_cfg);
    const int16_t at_zero  = shape_axis(0, seam_cfg);
    TEST_ASSERT_TRUE(at_zero > at_max14);
    TEST_ASSERT_TRUE((at_zero - at_max14) < 80); // Smooth 1-count step, no wrap jump

    // Boundary unwrap limits
    TEST_ASSERT_EQUAL_INT32(8191,  mt6701_unwrap_delta(8191, 0));
    TEST_ASSERT_EQUAL_INT32(-8192, mt6701_unwrap_delta(8192, 0));
}

// ---------------------------------------------------------------------------
// 12. Pulse-on-Toggle & Debounce Rapid-Toggle / Wraparound Edge Cases
// ---------------------------------------------------------------------------
void test_pulse_toggle_rapid_retrigger_and_millis_wraparound(void) {
    PulseToggleEngine eng(50, 15);
    eng.set_pulse_mask(0x0003U); // bits 0..1 pulsed, bits 2..3 latching

    // Seed with bit 0 pre-latched ON and bit 2 ON -> only latching bit 2 stays high
    TEST_ASSERT_EQUAL_HEX16(0x0004U, eng.update(0x0005U, 0xFFFFFFA0UL));

    // Rapid toggle ON->OFF->ON within 10 ms (<15 ms debounce) on bit 1 -> suppressed
    TEST_ASSERT_EQUAL_HEX16(0x0004U, eng.update(0x0007U, 0xFFFFFFB0UL));
    TEST_ASSERT_EQUAL_HEX16(0x0004U, eng.update(0x0005U, 0xFFFFFFB5UL));
    TEST_ASSERT_EQUAL_HEX16(0x0004U, eng.update(0x0007U, 0xFFFFFFBAUL));
    TEST_ASSERT_EQUAL_HEX16(0x0004U, eng.update(0x0007U, 0xFFFFFFC8UL)); // only 14 ms since last edge

    // 15 ms stable across 32-bit millis() wraparound -> fires 50 ms pulse!
    TEST_ASSERT_EQUAL_HEX16(0x0006U, eng.update(0x0007U, 0xFFFFFFC9UL)); // t = -55 before wrap
    // At t = 0xFFFFFFC9 + 20 = 0xFFFFFFDD, flip bit 1 OFF while pulse still active
    TEST_ASSERT_EQUAL_HEX16(0x0006U, eng.update(0x0005U, 0xFFFFFFDDUL));
    // At t = 0xFFFFFFDD + 15 = 0xFFFFFFEC, falling edge debounces and re-triggers pulse for 50 ms (until 0x0000001E)!
    TEST_ASSERT_EQUAL_HEX16(0x0006U, eng.update(0x0005U, 0xFFFFFFECUL));
    TEST_ASSERT_EQUAL_HEX16(0x0006U, eng.update(0x0005U, 0x0000001DUL)); // 1 ms left across wrap
    TEST_ASSERT_EQUAL_HEX16(0x0004U, eng.update(0x0005U, 0x0000001EUL)); // Expired cleanly

    // Pre-latched boot-ON bit 0 flipped OFF later -> fires falling-edge pulse
    TEST_ASSERT_EQUAL_HEX16(0x0004U, eng.update(0x0004U, 1000));
    TEST_ASSERT_EQUAL_HEX16(0x0005U, eng.update(0x0004U, 1015));
    TEST_ASSERT_EQUAL_HEX16(0x0004U, eng.update(0x0004U, 1065));
}

// ---------------------------------------------------------------------------
// 13. TEL Serial Telemetry Parser Tests
// ---------------------------------------------------------------------------
void test_tel_parser_valid_partial_saturation_and_malformed(void) {
    CockpitGameTelemetry_t tel = {};

    // Full 5-field Excavator/Loader frame with reverse gear
    TEST_ASSERT_TRUE(cockpit_parse_tel_line("TEL 14.2 1950 R 84 62", &tel));
    TEST_ASSERT_EQUAL_UINT16(142,  tel.speed_x10);
    TEST_ASSERT_EQUAL_UINT16(1950, tel.rpm);
    TEST_ASSERT_EQUAL_INT8(-1,     tel.gear);
    TEST_ASSERT_EQUAL_INT16(84,    tel.temp_c);
    TEST_ASSERT_EQUAL_UINT8(62,    tel.fuel_pct);

    // Case-insensitive + Neutral + tabs + omitted optional fuel_pct (defaults to 100)
    TEST_ASSERT_TRUE(cockpit_parse_tel_line("  tel\t0.0\t850\tn\t72  ", &tel));
    TEST_ASSERT_EQUAL_UINT16(0,   tel.speed_x10);
    TEST_ASSERT_EQUAL_UINT16(850, tel.rpm);
    TEST_ASSERT_EQUAL_INT8(0,     tel.gear);
    TEST_ASSERT_EQUAL_INT16(72,   tel.temp_c);
    TEST_ASSERT_EQUAL_UINT8(100,  tel.fuel_pct);

    // Positive numeric gear
    TEST_ASSERT_TRUE(cockpit_parse_tel_line("TEL 32.7 2200 6 91 45", &tel));
    TEST_ASSERT_EQUAL_UINT16(327, tel.speed_x10);
    TEST_ASSERT_EQUAL_INT8(6,     tel.gear);

    // Out-of-range saturation (both low and high bounds)
    TEST_ASSERT_TRUE(cockpit_parse_tel_line("TEL -12.5 -500 -9 -250 -10", &tel));
    TEST_ASSERT_EQUAL_UINT16(0,    tel.speed_x10);
    TEST_ASSERT_EQUAL_UINT16(0,    tel.rpm);
    TEST_ASSERT_EQUAL_INT8(-1,     tel.gear);
    TEST_ASSERT_EQUAL_INT16(-100,  tel.temp_c);
    TEST_ASSERT_EQUAL_UINT8(0,     tel.fuel_pct);

    TEST_ASSERT_TRUE(cockpit_parse_tel_line("TEL 9999.9 99999 150 999 150", &tel));
    TEST_ASSERT_EQUAL_UINT16(65535, tel.speed_x10);
    TEST_ASSERT_EQUAL_UINT16(65535, tel.rpm);
    TEST_ASSERT_EQUAL_INT8(99,      tel.gear);
    TEST_ASSERT_EQUAL_INT16(500,    tel.temp_c);
    TEST_ASSERT_EQUAL_UINT8(100,    tel.fuel_pct);

    // Malformed strings -> all must return false
    TEST_ASSERT_FALSE(cockpit_parse_tel_line(nullptr, &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("", &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("STATUS", &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("TELEMETRY 10 1500 1 80", &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("TEL 10.0 1500 1", &tel));           // Missing temp
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("TEL 10.0 1500 1 80 50 extra", &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("TEL nan 1500 1 80", &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("TEL inf 1500 1 80", &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("TEL 12a 1500 1 80", &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("TEL 12 1500r 1 80", &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("TEL 12 1500 X 80", &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("TEL 12 1500 1 80C", &tel));
    TEST_ASSERT_FALSE(cockpit_parse_tel_line("TEL 12 1500 1 80 50%", &tel));
}

// ---------------------------------------------------------------------------
// 14. USB HID Multi-Device Report Descriptor & Byte-Layout Invariants
// ---------------------------------------------------------------------------
static bool hid_desc_has_report_id(const uint8_t* desc, size_t len, uint8_t* out_id) {
    for (size_t i = 0; i + 1 < len; ) {
        const uint8_t b = desc[i];
        const uint8_t sz = (uint8_t)(b & 0x03U);
        const uint8_t dlen = (sz == 3U) ? 4U : sz;
        if (b == 0x85U && (i + 1U) < len) {
            if (out_id) *out_id = desc[i + 1U];
            return true;
        }
        i += (size_t)(1U + dlen);
    }
    return false;
}

static uint32_t hid_desc_total_input_bits(const uint8_t* desc, size_t len) {
    uint32_t rep_size = 0;
    uint32_t rep_cnt  = 0;
    uint32_t total    = 0;
    for (size_t i = 0; i < len; ) {
        const uint8_t b    = desc[i];
        const uint8_t sz   = (uint8_t)(b & 0x03U);
        const uint8_t dlen = (sz == 3U) ? 4U : sz;
        if (i + 1U + dlen > len) break;
        if (b == 0x75U && dlen == 1U) {
            rep_size = desc[i + 1U];
        } else if (b == 0x95U && dlen == 1U) {
            rep_cnt = desc[i + 1U];
        } else if (b == 0x81U && dlen == 1U) {
            total += rep_size * rep_cnt;
        }
        i += (size_t)(1U + dlen);
    }
    return total;
}

void test_usb_hid_multi_interface_descriptors_and_layouts(void) {
    // Packed wire sizes & offsets for TinyUSB 3-interface composite device (CFG_TUD_HID = 3)
    TEST_ASSERT_EQUAL_UINT32(12, (uint32_t)sizeof(CockpitHidStickReport_t));
    TEST_ASSERT_EQUAL_UINT32(0,  (uint32_t)offsetof(CockpitHidStickReport_t, axes));
    TEST_ASSERT_EQUAL_UINT32(8,  (uint32_t)offsetof(CockpitHidStickReport_t, buttons));

    TEST_ASSERT_EQUAL_UINT32(10, (uint32_t)sizeof(CockpitHidConsoleReport_t));
    TEST_ASSERT_EQUAL_UINT32(0,  (uint32_t)offsetof(CockpitHidConsoleReport_t, axes));
    TEST_ASSERT_EQUAL_UINT32(6,  (uint32_t)offsetof(CockpitHidConsoleReport_t, buttons));

    // USB descriptors (3 separate HID interfaces) MUST NOT embed Report ID (report_id = 0)
    TEST_ASSERT_FALSE(hid_desc_has_report_id(kHidDescStick, sizeof(kHidDescStick), nullptr));
    TEST_ASSERT_FALSE(hid_desc_has_report_id(kHidDescConsole, sizeof(kHidDescConsole), nullptr));
    TEST_ASSERT_EQUAL_HEX8(0xC0U, kHidDescStick[sizeof(kHidDescStick) - 1U]);
    TEST_ASSERT_EQUAL_HEX8(0xC0U, kHidDescConsole[sizeof(kHidDescConsole) - 1U]);

    // Total input bits derived from USB HID descriptors match struct wire sizes (12B & 10B)
    TEST_ASSERT_EQUAL_UINT32(96U, hid_desc_total_input_bits(kHidDescStick, sizeof(kHidDescStick)));
    TEST_ASSERT_EQUAL_UINT32(80U, hid_desc_total_input_bits(kHidDescConsole, sizeof(kHidDescConsole)));

    // BLE HID descriptors MUST embed Report ID 1 and match exact bit counts
    uint8_t ble_id_stick = 0;
    uint8_t ble_id_con   = 0;
    TEST_ASSERT_TRUE(hid_desc_has_report_id(kBleHidDescStick, sizeof(kBleHidDescStick), &ble_id_stick));
    TEST_ASSERT_TRUE(hid_desc_has_report_id(kBleHidDescConsole, sizeof(kBleHidDescConsole), &ble_id_con));
    TEST_ASSERT_EQUAL_UINT8(1U, ble_id_stick);
    TEST_ASSERT_EQUAL_UINT8(1U, ble_id_con);
    TEST_ASSERT_EQUAL_UINT32(96U, hid_desc_total_input_bits(kBleHidDescStick, sizeof(kBleHidDescStick)));
    TEST_ASSERT_EQUAL_UINT32(80U, hid_desc_total_input_bits(kBleHidDescConsole, sizeof(kBleHidDescConsole)));

    // Verify little-endian serialization & Console 32-bit button slot allocation (0..10, 11..16, 17..28)
    CockpitHidConsoleReport_t crpt = {};
    crpt.axes[0] = -32767;
    crpt.axes[1] = 0;
    crpt.axes[2] = 32767;
    const uint32_t local_btns = (0x07FFUL) | (0x07UL << 11) | (0x07UL << 14);
    const uint32_t virt_btns  = 0x0FFFUL;
    crpt.buttons = (local_btns & 0x0001FFFFUL) | ((virt_btns & 0x0FFFUL) << 17);
    const uint8_t* raw = (const uint8_t*)&crpt;
    TEST_ASSERT_EQUAL_HEX8(0x01U, raw[0]); // -32767 = 0x8001 little-endian
    TEST_ASSERT_EQUAL_HEX8(0x80U, raw[1]);
    TEST_ASSERT_EQUAL_HEX8(0xFFU, raw[4]); // +32767 = 0x7FFF little-endian
    TEST_ASSERT_EQUAL_HEX8(0x7FU, raw[5]);
    TEST_ASSERT_EQUAL_HEX32(0x1FFFFFFFUL, crpt.buttons); // Bits 0..28 set, 29..31 reserved 0
}

// ---------------------------------------------------------------------------
// 15. External 5V Charge-Only Rail Detection Threshold Tests
// ---------------------------------------------------------------------------
void test_usb_rail_detection_threshold(void) {
    TEST_ASSERT_FALSE(is_usb_rail_mv(0));
    TEST_ASSERT_FALSE(is_usb_rail_mv(3700));
    TEST_ASSERT_FALSE(is_usb_rail_mv(4200));
    TEST_ASSERT_FALSE(is_usb_rail_mv(4349));

    TEST_ASSERT_TRUE(is_usb_rail_mv(4350));
    TEST_ASSERT_TRUE(is_usb_rail_mv(5000));
}

// ---------------------------------------------------------------------------
// 16. Exhaustive Multi-Button & 4-Unit Simultaneous Full-Load Stress Tests
// ---------------------------------------------------------------------------
void test_grip_all_32_multi_button_combos(void) {
    // Exhaustive 2^5 = 32 combinations of [Thumb1, Thumb2, Thumb3, Trigger, PinkyShift]
    uint32_t tested = 0;
    for (uint8_t raw = 0; raw < 32U; ++raw) {
        const uint32_t out   = apply_pinky_shift(raw, 4, 4);
        const uint32_t base  = (uint32_t)(raw & 0x0FU);
        const bool     shift = (raw & 0x10U) != 0U;

        if (!shift) {
            TEST_ASSERT_EQUAL_HEX32(base, out);
            TEST_ASSERT_EQUAL_HEX32(0UL, out & 0xFFFFFFF0UL);
        } else {
            TEST_ASSERT_EQUAL_HEX32(base << 4, out);
            TEST_ASSERT_EQUAL_HEX32(0UL, out & 0x0000000FUL);
            TEST_ASSERT_EQUAL_HEX32(0UL, out & 0xFFFFFF00UL);
        }
        tested++;
    }
    TEST_ASSERT_EQUAL_UINT32(32U, tested);
    TEST_ASSERT_EQUAL_HEX32(0x0000000FUL, apply_pinky_shift(0x0FU, 4, 4));
    TEST_ASSERT_EQUAL_HEX32(0x000000F0UL, apply_pinky_shift(0x1FU, 4, 4));

    // Dynamic mid-hold transition: Thumb1 (bit 0) + Trigger (bit 3) -> press PinkyShift -> release PinkyShift
    uint32_t state = apply_pinky_shift(0x09U, 4, 4);
    TEST_ASSERT_EQUAL_HEX32(0x00000009UL, state);

    state = apply_pinky_shift(0x19U, 4, 4);
    TEST_ASSERT_EQUAL_HEX32(0x00000090UL, state);
    TEST_ASSERT_EQUAL_HEX32(0UL, state & 0x0000000FUL);

    // Release PinkyShift while still holding Thumb1 + Trigger -> zero stuck shifted bits
    state = apply_pinky_shift(0x09U, 4, 4);
    TEST_ASSERT_EQUAL_HEX32(0x00000009UL, state);
    TEST_ASSERT_EQUAL_HEX32(0UL, state & 0x000000F0UL);

    state = apply_pinky_shift(0x00U, 4, 4);
    TEST_ASSERT_EQUAL_HEX32(0x00000000UL, state);
}

void test_console_simultaneous_multi_button_and_pulses(void) {
    // Boot with pre-latched toggles (0x29 = bits 0, 3, 5) -> zero spurious pulses on boot
    PulseToggleEngine boot_eng(50, 15);
    boot_eng.set_pulse_mask(0x0055U); // even bits 0,2,4,6 pulsed; odd bits 1,3,5,7 latching
    TEST_ASSERT_EQUAL_HEX16(0x0028U, boot_eng.update(0x0029U, 100));
    TEST_ASSERT_EQUAL_HEX16(0x0028U, boot_eng.update(0x0029U, 115));
    TEST_ASSERT_EQUAL_HEX16(0x0028U, boot_eng.update(0x0029U, 165));

    PulseToggleEngine boot_all_pulsed(50, 15);
    boot_all_pulsed.set_pulse_mask(0x00FFU);
    TEST_ASSERT_EQUAL_HEX16(0x0000U, boot_all_pulsed.update(0x0029U, 100));
    TEST_ASSERT_EQUAL_HEX16(0x0000U, boot_all_pulsed.update(0x0029U, 150));

    // All 8 physical switches (0xFF) flipped simultaneously with mixed pulse + latching mask
    PulseToggleEngine eng(50, 15);
    eng.set_pulse_mask(0x0055U);
    TEST_ASSERT_EQUAL_HEX16(0x0000U, eng.update(0x0000U, 100));

    TEST_ASSERT_EQUAL_HEX16(0x0000U, eng.update(0x00FFU, 200));
    TEST_ASSERT_EQUAL_HEX16(0x0000U, eng.update(0x00FFU, 214));
    TEST_ASSERT_EQUAL_HEX16(0x00FFU, eng.update(0x00FFU, 215)); // All 4 pulsed + 4 latching active
    TEST_ASSERT_EQUAL_HEX16(0x00FFU, eng.update(0x00FFU, 264));
    TEST_ASSERT_EQUAL_HEX16(0x00AAU, eng.update(0x00FFU, 265)); // Pulsed expire, latching bits stay held

    // Toggle subset (bits 0, 1, 2 OFF) while bits 3..7 remain held -> raw = 0x00F8
    TEST_ASSERT_EQUAL_HEX16(0x00AAU, eng.update(0x00F8U, 300));
    TEST_ASSERT_EQUAL_HEX16(0x00AAU, eng.update(0x00F8U, 314));
    TEST_ASSERT_EQUAL_HEX16(0x00ADU, eng.update(0x00F8U, 315)); // Bits 0,2 falling pulse + bits 3,5,7 held
    TEST_ASSERT_EQUAL_HEX16(0x00ADU, eng.update(0x00F8U, 364));
    TEST_ASSERT_EQUAL_HEX16(0x00A8U, eng.update(0x00F8U, 365)); // Falling pulses expire cleanly

    // Simultaneous release of all remaining held switches to 0x00
    TEST_ASSERT_EQUAL_HEX16(0x00A8U, eng.update(0x0000U, 400));
    TEST_ASSERT_EQUAL_HEX16(0x0050U, eng.update(0x0000U, 415)); // Bits 4,6 falling pulse; latching bits cleared
    TEST_ASSERT_EQUAL_HEX16(0x0050U, eng.update(0x0000U, 464));
    TEST_ASSERT_EQUAL_HEX16(0x0000U, eng.update(0x0000U, 465));
    TEST_ASSERT_EQUAL_HEX16(0x0000U, eng.debounced_state());

    // Exact non-overlapping 32-bit dashboard button map invariants
    const uint32_t phys  = 0x000007FFUL; // bits 0..10 (11 physical switches)
    const uint32_t enc   = 0x0001F800UL; // bits 11..16 (3x2 encoder channels/buttons)
    const uint32_t touch = 0x1FFE0000UL; // bits 17..28 (12 virtual 7" touchscreen switches)

    TEST_ASSERT_EQUAL_HEX32(0x1FFE0000UL, 0x0FFFUL << 17);
    TEST_ASSERT_EQUAL_HEX32(0UL, phys & enc);
    TEST_ASSERT_EQUAL_HEX32(0UL, phys & touch);
    TEST_ASSERT_EQUAL_HEX32(0UL, enc & touch);
    TEST_ASSERT_EQUAL_HEX32(phys + enc + touch, phys | enc | touch);
    TEST_ASSERT_EQUAL_HEX32(0x1FFFFFFFUL, phys | enc | touch);

    CockpitHidConsoleReport_t rpt = {};
    rpt.buttons = phys | enc | touch;
    TEST_ASSERT_EQUAL_HEX32(0x1FFFFFFFUL, rpt.buttons);
    TEST_ASSERT_EQUAL_HEX32(0UL, rpt.buttons & 0xE0000000UL);
}

void test_four_unit_simultaneous_full_load(void) {
    DongleWatchdog wd(300);

    CockpitPacket_t p_left = {};
    p_left.unit_id  = UNIT_ID_LEFT;
    p_left.seq      = 1;
    p_left.axes[0]  = 32767;
    p_left.axes[1]  = -32767;
    p_left.axes[2]  = 32767;
    p_left.axes[3]  = -32767;
    p_left.buttons  = 0xFFFFFFFFUL;
    p_left.batt_mv  = 4150;
    p_left.batt_pct = 95;
    cockpit_packet_finalize(&p_left);
    TEST_ASSERT_TRUE(cockpit_packet_validate((const uint8_t*)&p_left, sizeof(p_left)));

    CockpitPacket_t p_right = {};
    p_right.unit_id  = UNIT_ID_RIGHT;
    p_right.seq      = 2;
    p_right.axes[0]  = -32767;
    p_right.axes[1]  = 32767;
    p_right.axes[2]  = -32767;
    p_right.axes[3]  = 32767;
    p_right.buttons  = 0xFFFFFFFFUL;
    p_right.batt_mv  = 3900;
    p_right.batt_pct = 65;
    p_right.flags    = PKT_FLAG_MAG_WARN;
    cockpit_packet_finalize(&p_right);
    TEST_ASSERT_TRUE(cockpit_packet_validate((const uint8_t*)&p_right, sizeof(p_right)));

    CockpitPacket_t p_con = {};
    p_con.unit_id  = UNIT_ID_CONSOLE;
    p_con.seq      = 3;
    p_con.axes[0]  = 32767;
    p_con.axes[1]  = -32767;
    p_con.axes[2]  = 32767;
    p_con.axes[3]  = 0;
    p_con.buttons  = 0xFFFFFFFFUL & 0x0001FFFFUL;
    p_con.batt_pct = 100;
    p_con.flags    = PKT_FLAG_USB_PWR;
    cockpit_packet_finalize(&p_con);
    TEST_ASSERT_TRUE(cockpit_packet_validate((const uint8_t*)&p_con, sizeof(p_con)));

    CockpitPacket_t p_disp = {};
    p_disp.unit_id  = UNIT_ID_DISPLAY;
    p_disp.seq      = 4;
    p_disp.buttons  = 0xFFFFFFFFUL & 0x00000FFFUL;
    p_disp.batt_pct = 100;
    p_disp.flags    = (uint8_t)(PKT_FLAG_USB_PWR | PKT_FLAG_PROFILE_CMD | cockpit_flags_pack_profile(VEHICLE_LOADER));
    cockpit_packet_finalize(&p_disp);
    TEST_ASSERT_TRUE(cockpit_packet_validate((const uint8_t*)&p_disp, sizeof(p_disp)));

    // Concurrent feed over interleaved ticks
    wd.on_packet(p_left,  1000);
    wd.on_packet(p_right, 1010);
    wd.on_packet(p_con,   1020);
    wd.on_packet(p_disp,  1030);

    for (uint8_t id = UNIT_ID_LEFT; id <= UNIT_ID_DISPLAY; ++id) {
        TEST_ASSERT_TRUE(wd.unit(id).online);
        TEST_ASSERT_TRUE(wd.consume_dirty(id));
        TEST_ASSERT_FALSE(wd.consume_dirty(id));
    }

    TEST_ASSERT_EQUAL_INT16(32767,  wd.unit(UNIT_ID_LEFT).axes[0]);
    TEST_ASSERT_EQUAL_INT16(-32767, wd.unit(UNIT_ID_LEFT).axes[1]);
    TEST_ASSERT_EQUAL_HEX32(0xFFFFFFFFUL, wd.unit(UNIT_ID_LEFT).buttons);

    TEST_ASSERT_EQUAL_INT16(-32767, wd.unit(UNIT_ID_RIGHT).axes[0]);
    TEST_ASSERT_EQUAL_INT16(32767,  wd.unit(UNIT_ID_RIGHT).axes[1]);
    TEST_ASSERT_EQUAL_HEX32(0xFFFFFFFFUL, wd.unit(UNIT_ID_RIGHT).buttons);
    TEST_ASSERT_EQUAL_HEX8(PKT_FLAG_MAG_WARN, wd.unit(UNIT_ID_RIGHT).flags);

    TEST_ASSERT_EQUAL_INT16(32767,  wd.unit(UNIT_ID_CONSOLE).axes[0]);
    TEST_ASSERT_EQUAL_INT16(-32767, wd.unit(UNIT_ID_CONSOLE).axes[1]);
    TEST_ASSERT_EQUAL_INT16(32767,  wd.unit(UNIT_ID_CONSOLE).axes[2]);
    TEST_ASSERT_EQUAL_HEX32(0x0001FFFFUL, wd.unit(UNIT_ID_CONSOLE).buttons);

    TEST_ASSERT_EQUAL_HEX32(0x00000FFFUL, wd.unit(UNIT_ID_DISPLAY).buttons);
    const uint32_t merged_console_btns =
        (wd.unit(UNIT_ID_CONSOLE).buttons & 0x0001FFFFUL) |
        ((wd.unit(UNIT_ID_DISPLAY).buttons & 0x0FFFUL) << 17);
    TEST_ASSERT_EQUAL_HEX32(0x1FFFFFFFUL, merged_console_btns);

    // Interleaved polarity-flipped updates for RIGHT, CONSOLE, DISPLAY while LEFT goes silent
    p_right.seq++;
    p_right.axes[0] = 32767;
    p_right.axes[1] = -32767;
    p_right.axes[2] = 32767;
    p_right.axes[3] = -32767;
    p_right.buttons = 0xAAAAAAAAUL;
    cockpit_packet_finalize(&p_right);
    wd.on_packet(p_right, 1150);
    TEST_ASSERT_TRUE(wd.consume_dirty(UNIT_ID_RIGHT));
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_LEFT));
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_CONSOLE));
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_DISPLAY));

    p_con.seq++;
    p_con.axes[0] = -32767;
    p_con.axes[1] = 32767;
    p_con.axes[2] = -32767;
    p_con.buttons = 0x00015555UL;
    cockpit_packet_finalize(&p_con);
    wd.on_packet(p_con, 1200);
    TEST_ASSERT_TRUE(wd.consume_dirty(UNIT_ID_CONSOLE));
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_LEFT));
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_RIGHT));
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_DISPLAY));

    p_disp.seq++;
    p_disp.buttons = 0x00000AAAUL;
    cockpit_packet_finalize(&p_disp);
    wd.on_packet(p_disp, 1250);
    TEST_ASSERT_TRUE(wd.consume_dirty(UNIT_ID_DISPLAY));
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_LEFT));
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_RIGHT));
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_CONSOLE));

    // At t=1300 (300 ms exact): no timeout yet
    TEST_ASSERT_EQUAL_UINT8(0U, wd.tick(1300));
    TEST_ASSERT_TRUE(wd.unit(UNIT_ID_LEFT).online);

    // At t=1301 (LEFT 301 ms stale): ONLY LEFT trips failsafe; RIGHT, CONSOLE, DISPLAY untouched
    TEST_ASSERT_EQUAL_UINT8(1U << 0, wd.tick(1301));
    TEST_ASSERT_FALSE(wd.unit(UNIT_ID_LEFT).online);
    TEST_ASSERT_TRUE(wd.consume_dirty(UNIT_ID_LEFT));
    for (int a = 0; a < 4; ++a) {
        TEST_ASSERT_EQUAL_INT16(0, wd.unit(UNIT_ID_LEFT).axes[a]);
    }
    TEST_ASSERT_EQUAL_HEX32(0UL, wd.unit(UNIT_ID_LEFT).buttons);
    TEST_ASSERT_EQUAL_UINT32(1U, wd.unit(UNIT_ID_LEFT).timeout_count);

    TEST_ASSERT_TRUE(wd.unit(UNIT_ID_RIGHT).online);
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_RIGHT));
    TEST_ASSERT_EQUAL_INT16(32767,  wd.unit(UNIT_ID_RIGHT).axes[0]);
    TEST_ASSERT_EQUAL_INT16(-32767, wd.unit(UNIT_ID_RIGHT).axes[1]);
    TEST_ASSERT_EQUAL_HEX32(0xAAAAAAAAUL, wd.unit(UNIT_ID_RIGHT).buttons);

    TEST_ASSERT_TRUE(wd.unit(UNIT_ID_CONSOLE).online);
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_CONSOLE));
    TEST_ASSERT_EQUAL_INT16(-32767, wd.unit(UNIT_ID_CONSOLE).axes[0]);
    TEST_ASSERT_EQUAL_INT16(32767,  wd.unit(UNIT_ID_CONSOLE).axes[1]);
    TEST_ASSERT_EQUAL_INT16(-32767, wd.unit(UNIT_ID_CONSOLE).axes[2]);
    TEST_ASSERT_EQUAL_HEX32(0x00015555UL, wd.unit(UNIT_ID_CONSOLE).buttons);

    TEST_ASSERT_TRUE(wd.unit(UNIT_ID_DISPLAY).online);
    TEST_ASSERT_FALSE(wd.consume_dirty(UNIT_ID_DISPLAY));
    TEST_ASSERT_EQUAL_HEX32(0x00000AAAUL, wd.unit(UNIT_ID_DISPLAY).buttons);
}

int main(int argc, char** argv) {
    (void)argc;
    (void)argv;
    UNITY_BEGIN();
    RUN_TEST(test_crc16_ccitt_false_standard_vector);
    RUN_TEST(test_packet_pack_and_validate);
    RUN_TEST(test_mt6701_unwrap_across_zero_seam);
    RUN_TEST(test_axis_shaping_center_deadzone_and_endpoints);
    RUN_TEST(test_axis_shaping_scurve_and_invert);
    RUN_TEST(test_console_non_centered_lever_scaling);
    RUN_TEST(test_pinky_shift_layer);
    RUN_TEST(test_pulse_on_toggle_latching_and_pulsed);
    RUN_TEST(test_dongle_300ms_failsafe_watchdog);
    RUN_TEST(test_battery_mv_to_pct_curve);
    RUN_TEST(test_profile_flag_pack_and_unpack);
    RUN_TEST(test_telemetry_packet_pack_and_validate);
    RUN_TEST(test_display_unit_300ms_watchdog);
    RUN_TEST(test_init_default_vehicle_profiles_all_units);
    RUN_TEST(test_apply_vehicle_profile_preserves_calibration);
    RUN_TEST(test_vehicle_mode_switching_shaping_responses);
    RUN_TEST(test_asymmetric_travel_and_clamping_bounds);
    RUN_TEST(test_boot_hold_setup_trigger_decisions);
    RUN_TEST(test_espnow_pairing_dual_rig_zero_interference);
    RUN_TEST(test_mt6701_frame_decode_and_field_health);
    RUN_TEST(test_mt6701_angle_wraparound_continuity);
    RUN_TEST(test_pulse_toggle_rapid_retrigger_and_millis_wraparound);
    RUN_TEST(test_tel_parser_valid_partial_saturation_and_malformed);
    RUN_TEST(test_usb_hid_multi_interface_descriptors_and_layouts);
    RUN_TEST(test_usb_rail_detection_threshold);
    RUN_TEST(test_grip_all_32_multi_button_combos);
    RUN_TEST(test_console_simultaneous_multi_button_and_pulses);
    RUN_TEST(test_four_unit_simultaneous_full_load);
    return UNITY_END();
}
