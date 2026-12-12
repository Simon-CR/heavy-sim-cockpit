#pragma once

#define LGFX_USE_V1
#include <Arduino.h>
#include <Wire.h>
#include <driver/i2c.h>
#include <LovyanGFX.hpp>
#include <lgfx/v1/platforms/esp32s3/Panel_RGB.hpp>
#include <lgfx/v1/platforms/esp32s3/Bus_RGB.hpp>

// Initializes the CH422G I2C I/O expander on Waveshare ESP32-S3-Touch-LCD-7:
//   SDA = GPIO8, SCL = GPIO9
//   EXIO1 (bit1) = GT911 TP_RST (pulsed LOW -> HIGH with INT=GPIO4 LOW to select 0x5D)
//   EXIO2 (bit2) = LCD Backlight Enable (DISP)
//   EXIO3 (bit3) = LCD_RST
//   EXIO4 (bit4) = SD_CS (kept HIGH)
inline void init_waveshare_7in_ch422g() {
    pinMode(GPIO_NUM_4, OUTPUT);
    digitalWrite(GPIO_NUM_4, LOW);

    Wire.begin(8, 9, 400000UL);

    // Enable CH422G push-pull output mode on IO0..IO7
    Wire.beginTransmission(0x24);
    Wire.write(0x01);
    Wire.endTransmission();

    // Hold TP_RST (bit1) LOW while LCD_RST (bit3) & SD_CS (bit4) are HIGH, backlight off briefly
    Wire.beginTransmission(0x38);
    Wire.write(0x18);
    Wire.endTransmission();
    delay(20);

    // Release TP_RST (bit1=1) and enable backlight DISP (bit2=1): 0x1E = 0b0001_1110
    Wire.beginTransmission(0x38);
    Wire.write(0x1E);
    Wire.endTransmission();
    delay(50);

    pinMode(GPIO_NUM_4, INPUT);
    // Release Arduino Wire on I2C_NUM_0 so LovyanGFX Touch_GT911 owns the I2C driver cleanly
    Wire.end();
}

class LGFX_Waveshare7 : public lgfx::LGFX_Device {
public:
    lgfx::Bus_RGB     _bus_instance;
    lgfx::Panel_RGB   _panel_instance;
    lgfx::Touch_GT911 _touch_instance;

    LGFX_Waveshare7() {
        {
            auto cfg = _panel_instance.config();
            cfg.memory_width  = 800;
            cfg.memory_height = 480;
            cfg.panel_width   = 800;
            cfg.panel_height  = 480;
            cfg.offset_x      = 0;
            cfg.offset_y      = 0;
            _panel_instance.config(cfg);
        }

        {
            auto cfg = _panel_instance.config_detail();
            cfg.use_psram = 1;
            _panel_instance.config_detail(cfg);
        }

        {
            auto cfg = _bus_instance.config();
            cfg.panel = &_panel_instance;

            // Blue B0..B4
            cfg.pin_d0  = GPIO_NUM_14;
            cfg.pin_d1  = GPIO_NUM_38;
            cfg.pin_d2  = GPIO_NUM_18;
            cfg.pin_d3  = GPIO_NUM_17;
            cfg.pin_d4  = GPIO_NUM_10;

            // Green G0..G5
            cfg.pin_d5  = GPIO_NUM_39;
            cfg.pin_d6  = GPIO_NUM_0;
            cfg.pin_d7  = GPIO_NUM_45;
            cfg.pin_d8  = GPIO_NUM_48;
            cfg.pin_d9  = GPIO_NUM_47;
            cfg.pin_d10 = GPIO_NUM_21;

            // Red R0..R4
            cfg.pin_d11 = GPIO_NUM_1;
            cfg.pin_d12 = GPIO_NUM_2;
            cfg.pin_d13 = GPIO_NUM_42;
            cfg.pin_d14 = GPIO_NUM_41;
            cfg.pin_d15 = GPIO_NUM_40;

            // Sync & Pixel Clock
            cfg.pin_henable = GPIO_NUM_5;   // DE
            cfg.pin_vsync   = GPIO_NUM_3;   // VSYNC
            cfg.pin_hsync   = GPIO_NUM_46;  // HSYNC
            cfg.pin_pclk    = GPIO_NUM_7;   // PCLK

            cfg.freq_write        = 15000000;
            cfg.hsync_polarity    = 0;
            cfg.hsync_front_porch = 8;
            cfg.hsync_pulse_width = 4;
            cfg.hsync_back_porch  = 43;
            cfg.vsync_polarity    = 0;
            cfg.vsync_front_porch = 8;
            cfg.vsync_pulse_width = 4;
            cfg.vsync_back_porch  = 12;
            cfg.pclk_idle_high    = 1;

            _bus_instance.config(cfg);
        }
        _panel_instance.setBus(&_bus_instance);

        {
            auto cfg = _touch_instance.config();
            cfg.x_min      = 0;
            cfg.x_max      = 800;
            cfg.y_min      = 0;
            cfg.y_max      = 480;
            cfg.pin_int    = GPIO_NUM_4;
            cfg.pin_rst    = -1;
            cfg.bus_shared = false;
            cfg.i2c_port   = I2C_NUM_0;
            cfg.i2c_addr   = 0x5D;
            cfg.freq       = 400000;
            cfg.pin_sda    = GPIO_NUM_8;
            cfg.pin_scl    = GPIO_NUM_9;
            _touch_instance.config(cfg);
        }
        _panel_instance.setTouch(&_touch_instance);

        setPanel(&_panel_instance);
    }
};
