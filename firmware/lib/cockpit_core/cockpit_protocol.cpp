#include "cockpit_protocol.h"

#include <ctype.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#if defined(__cplusplus)
static_assert(sizeof(CockpitPacket_t) == 22, "CockpitPacket_t packed size mismatch");
static_assert(sizeof(CockpitTelemetryPacket_t) == 19, "CockpitTelemetryPacket_t packed size mismatch");
static_assert(sizeof(CockpitHidStickReport_t) == 12, "CockpitHidStickReport_t packed size mismatch");
static_assert(sizeof(CockpitHidConsoleReport_t) == 10, "CockpitHidConsoleReport_t packed size mismatch");
#endif

uint16_t cockpit_crc16_ccitt_false(const uint8_t* data, size_t len) {
    uint16_t crc = 0xFFFFU;
    if (!data) {
        return crc;
    }
    for (size_t i = 0; i < len; ++i) {
        crc ^= (uint16_t)data[i] << 8;
        for (uint8_t bit = 0; bit < 8; ++bit) {
            if (crc & 0x8000U) {
                crc = (uint16_t)((crc << 1) ^ 0x1021U);
            } else {
                crc = (uint16_t)(crc << 1);
            }
        }
    }
    return crc;
}

void cockpit_packet_finalize(CockpitPacket_t* pkt) {
    if (!pkt) {
        return;
    }
    pkt->magic   = COCKPIT_PKT_MAGIC;
    pkt->version = COCKPIT_PKT_VERSION;
    pkt->crc16   = cockpit_crc16_ccitt_false(
        (const uint8_t*)pkt,
        offsetof(CockpitPacket_t, crc16)
    );
}

bool cockpit_packet_validate(const uint8_t* buf, size_t len) {
    if (!buf || len != sizeof(CockpitPacket_t)) {
        return false;
    }
    CockpitPacket_t pkt;
    memcpy(&pkt, buf, sizeof(CockpitPacket_t));
    if (pkt.magic != COCKPIT_PKT_MAGIC || pkt.version != COCKPIT_PKT_VERSION) {
        return false;
    }
    if (pkt.unit_id < UNIT_ID_LEFT || pkt.unit_id > UNIT_ID_DISPLAY) {
        return false;
    }
    const uint16_t expected_crc = cockpit_crc16_ccitt_false(
        (const uint8_t*)&pkt,
        offsetof(CockpitPacket_t, crc16)
    );
    return pkt.crc16 == expected_crc;
}

void cockpit_telemetry_finalize(CockpitTelemetryPacket_t* pkt) {
    if (!pkt) {
        return;
    }
    pkt->magic   = COCKPIT_TEL_MAGIC;
    pkt->version = COCKPIT_TEL_VERSION;
    pkt->crc16   = cockpit_crc16_ccitt_false(
        (const uint8_t*)pkt,
        offsetof(CockpitTelemetryPacket_t, crc16)
    );
}

bool cockpit_telemetry_validate(const uint8_t* buf, size_t len) {
    if (!buf || len != sizeof(CockpitTelemetryPacket_t)) {
        return false;
    }
    CockpitTelemetryPacket_t pkt;
    memcpy(&pkt, buf, sizeof(CockpitTelemetryPacket_t));
    if (pkt.magic != COCKPIT_TEL_MAGIC || pkt.version != COCKPIT_TEL_VERSION) {
        return false;
    }
    const uint16_t expected_crc = cockpit_crc16_ccitt_false(
        (const uint8_t*)&pkt,
        offsetof(CockpitTelemetryPacket_t, crc16)
    );
    return pkt.crc16 == expected_crc;
}

static bool ascii_iequals(const char* a, const char* b) {
    if (!a || !b) return false;
    while (*a && *b) {
        if (tolower((unsigned char)*a) != tolower((unsigned char)*b)) {
            return false;
        }
        ++a;
        ++b;
    }
    return *a == '\0' && *b == '\0';
}

bool cockpit_parse_tel_line(const char* line, CockpitGameTelemetry_t* out) {
    if (!line || !out) {
        return false;
    }

    char buf[128];
    const size_t raw_len = strlen(line);
    if (raw_len == 0 || raw_len >= sizeof(buf)) {
        return false;
    }
    memcpy(buf, line, raw_len + 1U);

    // Split into up to 7 whitespace-delimited tokens (TEL + 4..5 fields + overflow check)
    char* tokens[7] = {nullptr};
    size_t ntok = 0;
    char* p = buf;
    while (*p != '\0') {
        while (*p != '\0' && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) {
            ++p;
        }
        if (*p == '\0') {
            break;
        }
        if (ntok >= 7U) {
            return false;
        }
        tokens[ntok++] = p;
        while (*p != '\0' && *p != ' ' && *p != '\t' && *p != '\r' && *p != '\n') {
            ++p;
        }
        if (*p != '\0') {
            *p++ = '\0';
        }
    }

    // Require "TEL <speed> <rpm> <gear> <temp> [fuel]"
    if (ntok < 5U || ntok > 6U || !ascii_iequals(tokens[0], "TEL")) {
        return false;
    }

    char* endp = nullptr;
    float spd_f = strtof(tokens[1], &endp);
    if (endp == tokens[1] || *endp != '\0' || !isfinite(spd_f)) {
        return false;
    }
    if (spd_f < 0.0f) spd_f = 0.0f;
    if (spd_f > 6553.5f) spd_f = 6553.5f;
    const uint16_t speed_x10 = (uint16_t)lroundf(spd_f * 10.0f);

    long rpm_l = strtol(tokens[2], &endp, 10);
    if (endp == tokens[2] || *endp != '\0') {
        return false;
    }
    if (rpm_l < 0L) rpm_l = 0L;
    if (rpm_l > 65535L) rpm_l = 65535L;

    int8_t gear_val = 0;
    if (ascii_iequals(tokens[3], "R")) {
        gear_val = -1;
    } else if (ascii_iequals(tokens[3], "N")) {
        gear_val = 0;
    } else {
        long g_l = strtol(tokens[3], &endp, 10);
        if (endp == tokens[3] || *endp != '\0') {
            return false;
        }
        if (g_l < -1L) g_l = -1L;
        if (g_l > 99L) g_l = 99L;
        gear_val = (int8_t)g_l;
    }

    long temp_l = strtol(tokens[4], &endp, 10);
    if (endp == tokens[4] || *endp != '\0') {
        return false;
    }
    if (temp_l < -100L) temp_l = -100L;
    if (temp_l > 500L) temp_l = 500L;

    uint8_t fuel_val = 100U;
    if (ntok == 6U) {
        long fuel_l = strtol(tokens[5], &endp, 10);
        if (endp == tokens[5] || *endp != '\0') {
            return false;
        }
        if (fuel_l < 0L) fuel_l = 0L;
        if (fuel_l > 100L) fuel_l = 100L;
        fuel_val = (uint8_t)fuel_l;
    }

    out->speed_x10 = speed_x10;
    out->rpm       = (uint16_t)rpm_l;
    out->gear      = gear_val;
    out->temp_c    = (int16_t)temp_l;
    out->fuel_pct  = fuel_val;
    return true;
}
