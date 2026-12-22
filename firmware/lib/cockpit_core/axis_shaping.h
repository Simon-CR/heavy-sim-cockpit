#pragma once

#include <stdint.h>

typedef enum {
    PRESET_ISO    = 0,
    PRESET_SAE    = 1,
    PRESET_ENGCON = 2
} ControlPresetId_t;

typedef enum {
    VEHICLE_EXCAVATOR     = 0,
    VEHICLE_DOZER         = 1,
    VEHICLE_LOADER        = 2,
    VEHICLE_PROFILE_COUNT = 3
} VehicleProfileId_t;

struct AxisShapingProfile_t {
    uint8_t deadzone_pct[4];
    uint8_t expo_pct[4];
    bool    inverted[4];
};

struct AxisConfig_t {
    int32_t raw_min;
    int32_t raw_center;
    int32_t raw_max;
    uint8_t deadzone_pct;    // 0..25 (%)
    uint8_t expo_pct;        // 0..100 (% cubic/S-curve blend)
    bool    inverted;
    bool    is_centered;     // true = gimbal/roller; false = console lever
    bool    is_14bit_angle;  // true = MT6701 0..16383 wrap-safe delta
};

// Returns signed shortest angular delta (raw - center) in [-8192, +8191] for 14-bit MT6701.
int32_t mt6701_unwrap_delta(uint16_t raw14, uint16_t center14);

// Shapes a raw sensor/ADC reading into normalized signed 16-bit HID range [-32767..+32767].
int16_t shape_axis(int32_t raw, const AxisConfig_t& cfg);

// Initializes default calibration & shaping parameters for a given unit (1=Left, 2=Right, 3=Console).
void init_default_axis_configs(uint8_t unit_id, AxisConfig_t out_axes[4]);

// Applies tuning preset (ISO, SAE, Engcon) to deadzone/expo/inversion/logical mapping without wiping user min/center/max.
void apply_control_preset(uint8_t unit_id, ControlPresetId_t preset, AxisConfig_t axes[4], uint8_t axis_map[4]);

// Initializes default 3-vehicle shaping profiles (0=Excavator, 1=Bulldozer, 2=Wheel Loader) for a unit.
void init_default_vehicle_profiles(uint8_t unit_id, AxisShapingProfile_t out_profiles[3]);

// Applies a vehicle shaping profile to deadzone/expo/inversion without wiping calibrated min/center/max.
void apply_vehicle_profile(AxisConfig_t axes[4], const AxisShapingProfile_t& profile);
