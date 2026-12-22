#pragma once

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

static const uint8_t COCKPIT_PKT_MAGIC   = 0xA5U;
static const uint8_t COCKPIT_PKT_VERSION = 0x01U;
static const uint8_t COCKPIT_TEL_MAGIC   = 0xA6U;
static const uint8_t COCKPIT_TEL_VERSION = 0x01U;

typedef enum {
    UNIT_ID_NONE    = 0,
    UNIT_ID_LEFT    = 1,
    UNIT_ID_RIGHT   = 2,
    UNIT_ID_CONSOLE = 3,
    UNIT_ID_DISPLAY = 4,
    UNIT_ID_MAX     = 5
} CockpitUnitId_t;

enum {
    PKT_FLAG_MAG_WARN      = (1U << 0),
    PKT_FLAG_USB_PWR       = (1U << 1),
    PKT_FLAG_PAIRING       = (1U << 2),
    PKT_FLAG_PROFILE_CMD   = (1U << 3),
    PKT_FLAG_PROFILE_SHIFT = 4U,
    PKT_FLAG_PROFILE_MASK  = (0x03U << 4)
};

enum {
    TEL_FLAG_LEFT_ONLINE     = (1U << 0),
    TEL_FLAG_RIGHT_ONLINE    = (1U << 1),
    TEL_FLAG_LEFT_MAG_WARN   = (1U << 2),
    TEL_FLAG_RIGHT_MAG_WARN  = (1U << 3),
    TEL_FLAG_GAME_TEL_ACTIVE = (1U << 4)
};

static inline uint8_t cockpit_flags_pack_profile(uint8_t profile_id) {
    return (uint8_t)(((profile_id) & 0x03U) << PKT_FLAG_PROFILE_SHIFT);
}

static inline uint8_t cockpit_flags_unpack_profile(uint8_t flags) {
    return (uint8_t)((flags & PKT_FLAG_PROFILE_MASK) >> PKT_FLAG_PROFILE_SHIFT);
}

static inline uint8_t cockpit_axis_to_pct(int16_t val) {
    int32_t pct = (((int32_t)val + 32767L) * 100L + 32767L) / 65534L;
    if (pct < 0L) return 0U;
    if (pct > 100L) return 100U;
    return (uint8_t)pct;
}

// Packed little-endian wireless telemetry & control packet (SPEC_CONTRACT 4.1).
// Field layout matches SPEC_CONTRACT.md verbatim (20-byte payload + 2-byte CRC16 = 22 bytes).
typedef struct __attribute__((packed)) {
    uint8_t  magic;        // 0xA5
    uint8_t  version;      // 0x01
    uint8_t  unit_id;      // 1 = Left, 2 = Right, 3 = Console, 4 = 7" Display
    uint8_t  seq;          // Rolling sequence counter
    int16_t  axes[4];      // Signed 16-bit normalized [-32767..+32767]
    uint32_t buttons;      // Bitmask (up to 32 buttons)
    uint16_t batt_mv;      // Battery voltage in mV (0 if USB powered)
    uint8_t  batt_pct;     // 0..100
    uint8_t  flags;        // Bit0: mag_warn, Bit1: usb_pwr, Bit2: pairing, Bit3: profile_cmd, Bit4..5: profile_id
    uint16_t crc16;        // CRC-16/CCITT-FALSE over all preceding bytes
} CockpitPacket_t;

// Hub/Dongle -> 7" Display backchannel telemetry packet (19 bytes, packed, little-endian).
typedef struct __attribute__((packed)) {
    uint8_t  magic;          // 0xA6
    uint8_t  version;        // 0x01
    uint8_t  active_profile; // 0=Excavator, 1=Dozer, 2=Loader
    uint8_t  status_flags;   // bit0=L_online, bit1=R_online, bit2=L_mag_warn, bit3=R_mag_warn, bit4=game_tel_active
    uint8_t  left_batt_pct;
    uint8_t  right_batt_pct;
    uint8_t  lever_pct[3];   // 0..100% for Console Levers 1..3
    uint8_t  fuel_pct;
    int8_t   gear;           // -1=R, 0=N, 1..12
    uint16_t speed_x10;      // km/h * 10
    uint16_t rpm;
    int16_t  temp_c;
    uint16_t crc16;
} CockpitTelemetryPacket_t;

// USB HID Stick report (Interface 0 / Interface 1): 4 axes + 32 buttons (12 bytes, no Report ID)
typedef struct __attribute__((packed)) {
    int16_t  axes[4];
    uint32_t buttons;
} CockpitHidStickReport_t;

// USB HID Side Console report (Interface 2): 3 axes + 32 buttons (10 bytes, no Report ID)
typedef struct __attribute__((packed)) {
    int16_t  axes[3];
    uint32_t buttons;
} CockpitHidConsoleReport_t;

// Standard CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no reflection, no final XOR).
uint16_t cockpit_crc16_ccitt_false(const uint8_t* data, size_t len);

// Populates magic, version, and crc16 in pkt.
void cockpit_packet_finalize(CockpitPacket_t* pkt);

// Validates length, magic, version, unit_id (1..3), and CRC-16/CCITT-FALSE.
bool cockpit_packet_validate(const uint8_t* buf, size_t len);

// Populates magic, version, and crc16 in telemetry pkt.
void cockpit_telemetry_finalize(CockpitTelemetryPacket_t* pkt);

// Validates length, magic (0xA6), version (0x01), and CRC-16/CCITT-FALSE.
bool cockpit_telemetry_validate(const uint8_t* buf, size_t len);

// Parsed USB-CDC `TEL <speed_kmh> <rpm> <gear> <temp_c> [fuel_pct]` frame.
typedef struct {
    uint16_t speed_x10;
    uint16_t rpm;
    int8_t   gear;
    int16_t  temp_c;
    uint8_t  fuel_pct;
} CockpitGameTelemetry_t;

// Parses a `TEL` serial telemetry line with saturation clamping and strict syntax validation.
bool cockpit_parse_tel_line(const char* line, CockpitGameTelemetry_t* out);

#ifdef __cplusplus
}
#endif
