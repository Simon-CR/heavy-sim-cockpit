#include "axis_shaping.h"

#include <math.h>

static inline float clampf(float v, float lo, float hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

int32_t mt6701_unwrap_delta(uint16_t raw14, uint16_t center14) {
    int32_t r = (int32_t)(raw14 & 0x3FFFU);
    int32_t c = (int32_t)(center14 & 0x3FFFU);
    int32_t d = r - c;
    if (d > 8191) {
        d -= 16384;
    } else if (d < -8192) {
        d += 16384;
    }
    return d;
}

int16_t shape_axis(int32_t raw, const AxisConfig_t& cfg) {
    float norm = 0.0f;
    const uint8_t dz_pct = (cfg.deadzone_pct > 25U) ? 25U : cfg.deadzone_pct;
    const float dz = (float)dz_pct / 100.0f;

    if (cfg.is_centered) {
        int32_t d_val = 0;
        int32_t d_min = 0;
        int32_t d_max = 0;

        if (cfg.is_14bit_angle) {
            uint16_t r14 = (uint16_t)(raw & 0x3FFF);
            uint16_t c14 = (uint16_t)(cfg.raw_center & 0x3FFF);
            d_val = mt6701_unwrap_delta(r14, c14);
            d_min = mt6701_unwrap_delta((uint16_t)(cfg.raw_min & 0x3FFF), c14);
            d_max = mt6701_unwrap_delta((uint16_t)(cfg.raw_max & 0x3FFF), c14);
        } else {
            d_val = raw - cfg.raw_center;
            d_min = cfg.raw_min - cfg.raw_center;
            d_max = cfg.raw_max - cfg.raw_center;
        }

        // Handle reversed min/max calibration gracefully if user inverted magnet polarity
        if (d_min > 0 && d_max < 0) {
            int32_t tmp = d_min;
            d_min = d_max;
            d_max = tmp;
        }

        if (d_val >= 0) {
            float span = (d_max > 0) ? (float)d_max : 1.0f;
            norm = (float)d_val / span;
        } else {
            float span = (d_min < 0) ? (float)(-d_min) : 1.0f;
            norm = (float)d_val / span;  // negative
        }
        norm = clampf(norm, -1.0f, 1.0f);

        // Inner deadzone with smooth rescaling so output starts at 0 at the deadzone edge
        float abs_n = fabsf(norm);
        if (abs_n <= dz) {
            norm = 0.0f;
        } else if (dz < 0.99f) {
            float rescaled = (abs_n - dz) / (1.0f - dz);
            norm = (norm >= 0.0f) ? rescaled : -rescaled;
        }
    } else {
        // Non-centered linear lever: map [raw_min..raw_max] -> [-1.0..+1.0]
        int32_t span = cfg.raw_max - cfg.raw_min;
        if (span == 0) {
            norm = 0.0f;
        } else {
            float t = (float)(raw - cfg.raw_min) / (float)span;
            t = clampf(t, 0.0f, 1.0f);
            // Apply symmetric end-stop deadzone so pots reliably hit -1.0 and +1.0
            if (dz > 0.0f && dz < 0.45f) {
                if (t <= dz) {
                    t = 0.0f;
                } else if (t >= (1.0f - dz)) {
                    t = 1.0f;
                } else {
                    t = (t - dz) / (1.0f - 2.0f * dz);
                }
            }
            norm = t * 2.0f - 1.0f;
        }
    }

    // S-curve / cubic expo blending
    const uint8_t expo_clamped = (cfg.expo_pct > 100U) ? 100U : cfg.expo_pct;
    if (expo_clamped > 0U && cfg.is_centered) {
        const float k = (float)expo_clamped / 100.0f;
        norm = (1.0f - k) * norm + k * (norm * norm * norm);
    }

    if (cfg.inverted) {
        norm = -norm;
    }

    norm = clampf(norm, -1.0f, 1.0f);
    int32_t scaled = (int32_t)lroundf(norm * 32767.0f);
    if (scaled > 32767) scaled = 32767;
    if (scaled < -32767) scaled = -32767;
    return (int16_t)scaled;
}

void init_default_axis_configs(uint8_t unit_id, AxisConfig_t out_axes[4]) {
    if (!out_axes) return;
    if (unit_id == 3) {
        // Side Console: 3x B10K 12-bit ADC pots (0..4095) + unused 4th slot
        for (int i = 0; i < 3; ++i) {
            out_axes[i] = AxisConfig_t{
                120,    // raw_min
                2048,   // raw_center
                3975,   // raw_max
                2,      // deadzone_pct (end-stop margin)
                0,      // expo_pct (linear lever)
                false,  // inverted
                false,  // is_centered
                false   // is_14bit_angle
            };
        }
        out_axes[3] = AxisConfig_t{0, 0, 1, 0, 0, false, true, false};
    } else {
        // Left / Right Sticks:
        // Axes 0, 1 = Gimbal X, Y (+/-20 deg = ~ +/-910 counts around 8192)
        // Axes 2, 3 = Thumb Rollers R1, R2 (+/-35 deg = ~ +/-1593 counts around 8192)
        for (int i = 0; i < 2; ++i) {
            out_axes[i] = AxisConfig_t{
                8192 - 910,  // raw_min (-20 deg)
                8192,        // raw_center
                8192 + 910,  // raw_max (+20 deg)
                3,           // deadzone_pct
                25,          // expo_pct (gentle S-curve)
                false,       // inverted
                true,        // is_centered
                true         // is_14bit_angle
            };
        }
        for (int i = 2; i < 4; ++i) {
            out_axes[i] = AxisConfig_t{
                8192 - 1593, // raw_min (-35 deg)
                8192,        // raw_center
                8192 + 1593, // raw_max (+35 deg)
                4,           // deadzone_pct
                30,          // expo_pct
                false,       // inverted
                true,        // is_centered
                true         // is_14bit_angle
            };
        }
    }
}

void apply_control_preset(uint8_t unit_id, ControlPresetId_t preset, AxisConfig_t axes[4], uint8_t axis_map[4]) {
    if (!axes || !axis_map) return;

    // Default 1:1 axis order
    for (int i = 0; i < 4; ++i) {
        axis_map[i] = (uint8_t)i;
    }

    if (unit_id == 3) {
        // Console levers stay linear with clean end-stop deadzone
        for (int i = 0; i < 3; ++i) {
            axes[i].deadzone_pct = 2;
            axes[i].expo_pct     = 0;
        }
        return;
    }

    switch (preset) {
        case PRESET_SAE:
            // SAE excavator pattern: crisp center response
            axes[0].deadzone_pct = 3;
            axes[1].deadzone_pct = 3;
            axes[0].expo_pct     = 20;
            axes[1].expo_pct     = 20;
            axes[2].deadzone_pct = 4;
            axes[3].deadzone_pct = 4;
            axes[2].expo_pct     = 25;
            axes[3].expo_pct     = 25;
            // On SAE, Y-axis boom/stick convention differs from ISO; keep physical axes[1] inverted option clean
            axes[1].inverted     = true;
            break;

        case PRESET_ENGCON:
            // Engcon tiltrotator precision: ultra-low deadzone + high S-curve on thumb rollers
            axes[0].deadzone_pct = 2;
            axes[1].deadzone_pct = 2;
            axes[0].expo_pct     = 30;
            axes[1].expo_pct     = 30;
            axes[2].deadzone_pct = 2;
            axes[3].deadzone_pct = 2;
            axes[2].expo_pct     = 45;
            axes[3].expo_pct     = 45;
            axes[1].inverted     = false;
            break;

        case PRESET_ISO:
        default:
            axes[0].deadzone_pct = 3;
            axes[1].deadzone_pct = 3;
            axes[0].expo_pct     = 25;
            axes[1].expo_pct     = 25;
            axes[2].deadzone_pct = 4;
            axes[3].deadzone_pct = 4;
            axes[2].expo_pct     = 30;
            axes[3].expo_pct     = 30;
            axes[1].inverted     = false;
            break;
    }
}

void init_default_vehicle_profiles(uint8_t unit_id, AxisShapingProfile_t out_profiles[3]) {
    if (!out_profiles) return;

    if (unit_id == 3) {
        // Side Console: levers 0..2 dz=2, expo=0 across all 3 vehicle modes
        for (int p = 0; p < VEHICLE_PROFILE_COUNT; ++p) {
            out_profiles[p] = AxisShapingProfile_t{
                {2, 2, 2, 0},
                {0, 0, 0, 0},
                {false, false, false, false}
            };
        }
        return;
    }

    // Profile 0: Excavator (default) - gimbal X/Y dz=3, expo=25; rollers R1/R2 dz=3, expo=35
    out_profiles[VEHICLE_EXCAVATOR] = AxisShapingProfile_t{
        {3, 3, 3, 3},
        {25, 25, 35, 35},
        {false, false, false, false}
    };

    if (unit_id == 2) {
        // Right Stick
        // Profile 1: Bulldozer blade X/Y dz=2, expo=30; rollers dz=3, expo=20
        out_profiles[VEHICLE_DOZER] = AxisShapingProfile_t{
            {2, 2, 3, 3},
            {30, 30, 20, 20},
            {false, false, false, false}
        };
        // Profile 2: Wheel Loader boom/bucket X/Y dz=3, expo=25; rollers dz=3, expo=25
        out_profiles[VEHICLE_LOADER] = AxisShapingProfile_t{
            {3, 3, 3, 3},
            {25, 25, 25, 25},
            {false, false, false, false}
        };
    } else {
        // Left Stick (default for unit_id == 1)
        // Profile 1: Bulldozer tracks/steer X/Y dz=4, expo=10; rollers dz=3, expo=20
        out_profiles[VEHICLE_DOZER] = AxisShapingProfile_t{
            {4, 4, 3, 3},
            {10, 10, 20, 20},
            {false, false, false, false}
        };
        // Profile 2: Wheel Loader Left X (steer) dz=3, expo=45; Left Y (drive) dz=4, expo=15; rollers dz=3, expo=25
        out_profiles[VEHICLE_LOADER] = AxisShapingProfile_t{
            {3, 4, 3, 3},
            {45, 15, 25, 25},
            {false, false, false, false}
        };
    }
}

void apply_vehicle_profile(AxisConfig_t axes[4], const AxisShapingProfile_t& profile) {
    if (!axes) return;
    for (int i = 0; i < 4; ++i) {
        axes[i].deadzone_pct = (profile.deadzone_pct[i] > 25U) ? 25U : profile.deadzone_pct[i];
        axes[i].expo_pct     = (profile.expo_pct[i] > 100U) ? 100U : profile.expo_pct[i];
        axes[i].inverted     = profile.inverted[i];
    }
}
