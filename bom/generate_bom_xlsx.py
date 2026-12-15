#!/usr/bin/env python3
"""Generate the formula-driven HeavySim Cockpit multi-tab BOM workbook."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


@dataclass(frozen=True)
class AliExpressItem:
    cart_no: int
    scope: str  # "Stick", "Dashboard", "Shared"
    category: str
    name: str
    search_term: str
    url: str
    tier: str
    qty_stick: int
    qty_dash: int
    pack_size: int
    pack_price_cad: float
    extra_ship_cad: float
    tag: str
    highlight: str  # "none", "amber", "blue"
    notes: str


@dataclass(frozen=True)
class SharedLocalItem:
    ref: str
    category: str
    name: str
    search_term: str
    tier: str
    qty_stick: int
    qty_dash: int
    pack_size: int
    pack_price_cad: float
    extra_ship_cad: float
    tag: str
    notes: str


@dataclass(frozen=True)
class AltRefItem:
    ref: str
    replaces: str
    name: str
    search_term: str
    source: str
    qty_stick: int
    qty_dash: int
    pack_size: int
    pack_price_cad: float
    notes: str


ALIEXPRESS_ITEMS: tuple[AliExpressItem, ...] = (
    AliExpressItem(
        cart_no=1,
        scope="Dashboard",
        category="Display",
        name="Waveshare ESP32-S3-Touch-LCD-7 (With Touch, 800x480, 345 nits, 8MB Flash/8MB PSRAM)",
        search_term="Waveshare ESP32-S3-Touch-LCD-7 800x480",
        url="https://www.aliexpress.com/item/1005009051165419.html",
        tier="Std (Free ship)",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=65.38,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Where used: console_lid_housing. 345-nit 8MB Flash/8MB PSRAM model; Choice alt item 1005008003470864 is C$83.68. Plug hub into USB port (NOT UART).",
    ),
    AliExpressItem(
        cart_no=2,
        scope="Dashboard",
        category="Dashboard MCU",
        name="ESP32-S3-DevKitC-1 (N16R8, pre-soldered headers)",
        search_term="ESP32-S3-DevKitC-1 N16R8 soldered",
        url="https://www.aliexpress.com/item/1005013182996380.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=13.29,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Where used: console_devkit_cradle (zip-tie mounted); avoids extra main_controller PCBA (~C$65-100 saved). Plug into USB OTG port.",
    ),
    AliExpressItem(
        cart_no=3,
        scope="Stick",
        category="Sensors",
        name="MT6701CT-STD Magnetic Encoder IC (SOP-8 bare, 10pcs/lot)",
        search_term="MT6701CT-STD SOP-8 magnetic encoder IC",
        url="https://www.aliexpress.com/item/1005009198260802.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=12.28,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 2 sticks",
        highlight="amber",
        notes="Where used: 2x gimbal X/Y pods + 2x grip thumb rollers per stick. 10-pack covers 2 sticks (8 used + 2 spares); 2 packs cover 4 sticks. Hand-solder on PCB-03.",
    ),
    AliExpressItem(
        cart_no=4,
        scope="Dashboard",
        category="USB-C Hub",
        name="RSHTECH Slim 4-Port USB-C 3.2 Hub (Space Gray)",
        search_term="RSHTECH 4 port USB-C 3.2 hub slim",
        url="https://www.aliexpress.com/item/1005006997291414.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=19.99,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Where used: inside 324x140mm console_housing feeding DevKitC-1, Waveshare 7in, L-CHG, and R-CHG.",
    ),
    AliExpressItem(
        cart_no=5,
        scope="Dashboard",
        category="USB-C Bulkheads",
        name="Panel-Mount USB-C Female 90-deg Pigtail Cable (28mm M3 flange, 30cm 3A)",
        search_term="panel mount USB-C female 90 degree cable 28mm M3",
        url="https://www.aliexpress.com/item/1005008953133575.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=4,
        pack_size=1,
        pack_price_cad=7.23,
        extra_ship_cad=0.0,
        tag="4/Dash (C$28.92)",
        highlight="none",
        notes="Where used: 4 recessed rear I/O ports (L-CHG, PC-LINK, 5V-PWR, R-CHG; 28mm M3 flange pitch).",
    ),
    AliExpressItem(
        cart_no=6,
        scope="Dashboard",
        category="USB-C Cables",
        name="Short 20cm USB-C to USB-C Jumper Cable",
        search_term="20cm short USB-C to USB-C cable 3A",
        url="https://www.aliexpress.com/item/1005010471528614.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=2,
        pack_size=1,
        pack_price_cad=4.71,
        extra_ship_cad=0.0,
        tag="2/Dash (C$9.42)",
        highlight="none",
        notes="Where used: internal jumpers (Hub -> DevKitC-1 USB OTG port and Hub -> Waveshare 7in USB port through rear hinge notch).",
    ),
    AliExpressItem(
        cart_no=7,
        scope="Dashboard",
        category="USB-C Cables",
        name="UGREEN 2m USB-C to USB-C 3A Host Cable",
        search_term="UGREEN USB-C to USB-C cable 2m 60W",
        url="https://www.aliexpress.com/item/1005006502574981.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=10.28,
        extra_ship_cad=0.0,
        tag="1-for-1 (Dash Host)",
        highlight="none",
        notes="Where used: PC-LINK host cable for dashboard. Sticks wired directly to PC WITHOUT a dashboard use LOC-S04 instead.",
    ),
    AliExpressItem(
        cart_no=8,
        scope="Dashboard",
        category="Console I/O",
        name="PCF8574 I2C I/O Expander Breakout Module (0x20)",
        search_term="PCF8574 I2C IO expander module",
        url="https://www.aliexpress.com/item/1005007138184075.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=2.11,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Where used: console interior; reads panel switches (Master, Start, E-Stop, Lights, 3-Way x2, Quick, Ign) at 100kHz I2C. Verify pull-ups.",
    ),
    AliExpressItem(
        cart_no=9,
        scope="Dashboard",
        category="Console Wiring",
        name="Female-to-Female DuPont Jumper Wires (20cm, 40-pin ribbon)",
        search_term="20cm female to female dupont jumper wire 40pin",
        url="https://www.aliexpress.com/item/32966292996.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=15,
        pack_size=40,
        pack_price_cad=3.75,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 2 Dash",
        highlight="amber",
        notes="Where used: console switch-to-PCF8574 & DevKitC-1 harness. 40-wire ribbon covers BOTH 1 and 2 dashboards (15 wires/dash, 10 spares at 2D).",
    ),
    AliExpressItem(
        cart_no=10,
        scope="Stick",
        category="Cables",
        name="JST-GH 1.25mm 5-Pin Double-Ended Silicone Cable (15cm, 5pcs/lot)",
        search_term="JST GH 1.25mm 5 pin double ended silicone cable 15cm",
        url="https://www.aliexpress.com/item/1005008927483634.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=5,
        pack_price_cad=8.12,
        extra_ship_cad=0.0,
        tag="BULK: 2pks=2S / 4pks=4S",
        highlight="amber",
        notes="Where used: 2x gimbal MT6701 + 2x grip thumb rollers per stick. 2 packs (10pcs) cover 2 sticks; 4 packs (20pcs) cover 4 sticks.",
    ),
    AliExpressItem(
        cart_no=11,
        scope="Stick",
        category="Cables",
        name="JST-GH 1.25mm 8-Pin Double-Ended Silicone Cable (20cm, 10pcs/lot)",
        search_term="JST GH 1.25mm 8 pin double ended silicone cable 20cm",
        url="https://www.aliexpress.com/item/1005005686549763.html",
        tier="Std (+C$6.64 ship)",
        qty_stick=1,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=8.63,
        extra_ship_cad=6.64,
        tag="BULK: 1 pack / 1-10 Sticks",
        highlight="amber",
        notes="Where used: hollow 10mm gimbal shaft harness (main_controller -> grip_control_pcb). 1 pack (C$8.63 + C$6.64 ship) covers 1-10 sticks.",
    ),
    AliExpressItem(
        cart_no=12,
        scope="Stick",
        category="Cables",
        name="JST-GH 1.25mm 2-Pin Single-Ended Pigtail Cable (15cm, 5pcs/lot)",
        search_term="JST GH 1.25mm 2 pin single ended cable 15cm",
        url="https://www.aliexpress.com/item/1005008927483634.html",
        tier="Choice",
        qty_stick=5,
        qty_dash=0,
        pack_size=5,
        pack_price_cad=5.58,
        extra_ship_cad=0.0,
        tag="1 pack / stick",
        highlight="none",
        notes="Where used: grip tactile switches + index trigger -> grip_control_pcb J_SW1..J_SW5 (5/stick).",
    ),
    AliExpressItem(
        cart_no=13,
        scope="Stick",
        category="Bearings",
        name="F608-2RS Flanged Ball Bearing (8x22x7mm, 10pcs/lot)",
        search_term="F608-2RS flanged ball bearing 8x22x7mm",
        url="https://www.aliexpress.com/item/1005009884662205.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=12.28,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-2 Sticks",
        highlight="amber",
        notes="Where used: gimbal housing towers & outer frame (4/stick). 1 pack (10pcs) covers 1 or 2 sticks; 2 packs cover 4 sticks with 4 spares.",
    ),
    AliExpressItem(
        cart_no=14,
        scope="Stick",
        category="Bearings",
        name="625-2RS Ball Bearing (5x16x5mm, 10pcs/lot)",
        search_term="625-2RS ball bearing 5x16x5mm",
        url="https://www.aliexpress.com/item/1005006035549112.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=15.99,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Sticks",
        highlight="amber",
        notes="Where used: cam follower bearings on cam_arm pivots (2/stick). 1 pack (10pcs) covers 1, 2, AND 4 sticks (8 used + 2 spares).",
    ),
    AliExpressItem(
        cart_no=15,
        scope="Stick",
        category="Bearings",
        name="F683ZZ Flanged Micro Ball Bearing (3x7x3mm, 10pcs/lot)",
        search_term="F683ZZ flanged ball bearing 3x7x3mm",
        url="https://www.aliexpress.com/item/1005006460368683.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=17.78,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-2 Sticks",
        highlight="amber",
        notes="Where used: inside each thumb_roller_wheel (4/stick). 1 pack covers 1 or 2 sticks; 2 packs cover 4 sticks with 4 spares.",
    ),
    AliExpressItem(
        cart_no=16,
        scope="Stick",
        category="Magnets",
        name="6x2.5mm Diametrically Magnetized N52 Disc Magnet (10pcs/lot)",
        search_term="6x2.5mm diametrically magnetized N52 neodymium magnet",
        url="https://www.aliexpress.com/item/1005012000796092.html",
        tier="Std (Free ship)",
        qty_stick=4,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=28.79,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-2 Sticks",
        highlight="amber",
        notes="Where used: shaft stubs & thumb rollers (4/stick). CRITICAL: must be DIAMETRIC (radial), NOT axial! 1 pack covers 1-2 sticks.",
    ),
    AliExpressItem(
        cart_no=17,
        scope="Stick",
        category="Springs",
        name="Steel Extension Spring (8mm OD x 25mm L x 1.0mm Wire, 5pcs/lot)",
        search_term="extension spring 8mm OD 25mm length 1.0mm wire",
        url="https://www.aliexpress.com/item/1005006443954280.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=5,
        pack_price_cad=5.79,
        extra_ship_cad=0.0,
        tag="1p=1S / 2p=2S / 4p=4S",
        highlight="none",
        notes="Where used: gimbal return springs (4/stick) anchored on M4x10 screws (LOC-SH04). 1 pack/stick (+1 spare/pack).",
    ),
    AliExpressItem(
        cart_no=18,
        scope="Stick",
        category="Springs",
        name="Torsion Spring (0.5mm Wire, ~6mm OD, 180-deg, 5pcs/lot)",
        search_term="torsion spring 0.5mm wire 6mm OD 180 degree",
        url="https://www.aliexpress.com/item/1005005916364357.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=5,
        pack_price_cad=5.53,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-2 Sticks",
        highlight="amber",
        notes="Where used: proportional thumb rollers (2/stick). 1 pack covers 1 or 2 sticks; 2 packs cover 4 sticks.",
    ),
    AliExpressItem(
        cart_no=19,
        scope="Stick",
        category="Grip Switches",
        name="6x6x5mm Tactile Pushbutton Switch (50pcs/lot)",
        search_term="6x6x5mm tactile push button switch 4 pin",
        url="https://www.aliexpress.com/item/32873398324.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=50,
        pack_price_cad=3.18,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-12 Sticks",
        highlight="amber",
        notes="Where used: 3 thumb + 1 pinky backstop cradles per grip (4/stick). 1 pack (50pcs) covers 1, 2, AND 4+ sticks.",
    ),
    AliExpressItem(
        cart_no=20,
        scope="Stick",
        category="Grip Switches",
        name="KW11-3Z-1 Mini Lever Microswitch (10pcs/lot)",
        search_term="KW11-3Z-1 mini micro limit switch lever",
        url="https://www.aliexpress.com/item/1005008554327800.html",
        tier="Choice",
        qty_stick=1,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=3.82,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-10 Sticks",
        highlight="amber",
        notes="Where used: grip index trigger switch (1/stick). 1 pack (10pcs) covers 1, 2, AND 4+ sticks.",
    ),
    AliExpressItem(
        cart_no=21,
        scope="Dashboard",
        category="Console Controls",
        name="WH148 16mm B10K Linear Potentiometer (6mm D-Shaft)",
        search_term="WH148 B10K 10K linear potentiometer 15mm shaft",
        url="https://www.aliexpress.com/item/1005006749836985.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=2,
        pack_size=1,
        pack_price_cad=1.96,
        extra_ship_cad=0.0,
        tag="2/Dash (C$3.92)",
        highlight="none",
        notes="Where used: console Left Wing friction levers (THR GPIO2 + AUX GPIO5). Tie unused POT3 GPIO4 to GND.",
    ),
    AliExpressItem(
        cart_no=22,
        scope="Dashboard",
        category="Console Controls",
        name="EC11 Rotary Encoder w/ Push Switch (20mm D-shaft, 5pcs/lot)",
        search_term="EC11 rotary encoder with push switch 20mm D shaft",
        url="https://www.aliexpress.com/item/1005004908084537.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=5,
        pack_price_cad=6.79,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Dash",
        highlight="amber",
        notes="Where used: console Center Tray CAT RPM dial (GPIO38/39/40). 1 pack (5pcs) covers 1 AND 2 dashboards.",
    ),
    AliExpressItem(
        cart_no=23,
        scope="Dashboard",
        category="Console Controls",
        name="RS1010 3-Position 1P3T Rotary Selector Switch (5pcs/lot)",
        search_term="RS1010 3 position rotary selector switch 1P3T",
        url="https://www.aliexpress.com/item/1005011634727608.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=5,
        pack_price_cad=7.25,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Dash",
        highlight="amber",
        notes="Where used: console Center Tray IGN OFF-ACC-ON selector. 1 pack (5pcs) covers 1 AND 2 dashboards.",
    ),
    AliExpressItem(
        cart_no=24,
        scope="Dashboard",
        category="Console Controls",
        name="19mm Green Illuminated Momentary Pushbutton (3-6V LED)",
        search_term="19mm green LED momentary metal push button 3-6V",
        url="https://www.aliexpress.com/item/1005006477375437.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=5.09,
        extra_ship_cad=0.0,
        tag="1-for-1 (3-6V ONLY)",
        highlight="none",
        notes="Where used: console Center Tray START button. CRITICAL: 3-6V LED ONLY (NOT 12V/24V); wire 220-ohm resistor (LOC-D04) in series.",
    ),
    AliExpressItem(
        cart_no=25,
        scope="Dashboard",
        category="Console Controls",
        name="16mm Amber/Yellow Momentary Pushbutton (3-6V)",
        search_term="16mm yellow amber momentary metal push button 3-6V",
        url="https://www.aliexpress.com/item/1005006477375437.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=4.89,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Where used: console Center Tray QUICK coupler button (16.2mm cutout).",
    ),
    AliExpressItem(
        cart_no=26,
        scope="Dashboard",
        category="Console Controls",
        name="40mm Red Mushroom E-Stop Pushbutton (22mm mount)",
        search_term="22mm 40mm red mushroom emergency stop push button",
        url="https://www.aliexpress.com/item/1005006921918648.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=5.45,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Where used: console Right Safety Wing ESTOP (22.2mm panel mount).",
    ),
    AliExpressItem(
        cart_no=27,
        scope="Dashboard",
        category="Console Controls",
        name="12mm Toggle Switch w/ Red Safety Flip-Guard Cover (3pcs/lot)",
        search_term="12mm toggle switch red safety flip cover guard",
        url="https://www.aliexpress.com/item/1005009667863254.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=3,
        pack_price_cad=12.59,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-3 Dash",
        highlight="amber",
        notes="Where used: console Right Safety Wing MASTER switch. 1 pack (3pcs) covers 1 AND 2 dashboards.",
    ),
    AliExpressItem(
        cart_no=28,
        scope="Shared",
        category="Fasteners",
        name="Brass Heat-Set Threaded Inserts Assortment Kit M2-M6 (400pcs)",
        search_term="brass heat set threaded insert assortment kit M2 M3 M4 M5 M6",
        url="https://www.aliexpress.com/item/1005012977889924.html",
        tier="Choice",
        qty_stick=40,
        qty_dash=43,
        pack_size=400,
        pack_price_cad=24.91,
        extra_ship_cad=0.0,
        tag="SHARED + FLAGGED KIT",
        highlight="blue",
        notes="FLAGGED KIT (SHARED Sticks+Dash): 1 kit covers 1 rig (~123 inserts); see Tab 4 Sec C for exact per-size M3/M4/M5/M6 counts.",
    ),
    AliExpressItem(
        cart_no=29,
        scope="Stick",
        category="Fasteners (Non-Ferrous)",
        name="M2.5 x 6 mm Nylon Pan-Head Screw, Non-Ferrous (55pcs/lot)",
        search_term="M2.5x6mm nylon pan head screw",
        url="https://www.aliexpress.com/item/1005009390141792.html",
        tier="Choice",
        qty_stick=10,
        qty_dash=0,
        pack_size=55,
        pack_price_cad=3.26,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Sticks",
        highlight="amber",
        notes="Where used: non-magnetic near MT6701 sensors (8 pod screws + 2 grip PCB/stick). 1 pack covers 1, 2, AND 4 sticks.",
    ),
    AliExpressItem(
        cart_no=30,
        scope="Stick",
        category="Fasteners (Non-Ferrous)",
        name="M3 x 10 mm Nylon Pan-Head Screw, Non-Ferrous (55pcs/lot)",
        search_term="M3x10mm nylon pan head screw",
        url="https://www.aliexpress.com/item/1005009390141792.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=55,
        pack_price_cad=3.79,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-27 Sticks",
        highlight="amber",
        notes="Where used: magnet shaft stub retention near MT6701 (2/stick). 1 pack covers 1, 2, AND 4 sticks.",
    ),
    AliExpressItem(
        cart_no=31,
        scope="Stick",
        category="Fasteners (Non-Ferrous)",
        name="M3 x 22 mm Nylon Pan-Head Screw, Non-Ferrous (55pcs/lot)",
        search_term="M3x22mm nylon pan head screw",
        url="https://www.aliexpress.com/item/1005009390141792.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=55,
        pack_price_cad=4.13,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-27 Sticks",
        highlight="amber",
        notes="Where used: cantilevered thumb roller axles near MT6701 (2/stick). 1 pack covers 1, 2, AND 4 sticks.",
    ),
    AliExpressItem(
        cart_no=32,
        scope="Stick",
        category="Fasteners",
        name="M8 x 35 mm Hex Head Bolt + Nut + Washers (2 sets/lot)",
        search_term="M8x35mm hex bolt nut washer stainless",
        url="https://www.aliexpress.com/item/1005013227214213.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=2,
        pack_price_cad=7.29,
        extra_ship_cad=0.0,
        tag="FLAGGED: Cheaper local",
        highlight="blue",
        notes="FLAGGED OVERPRICED: C$7.29 for 2 sets vs ~C$1.50/set locally (see ALT-M8-LOC in Sec C). Where used: clamps cam coupler + cam plate.",
    ),
    AliExpressItem(
        cart_no=33,
        scope="Shared",
        category="Fasteners",
        name="M3-M8 Nylon Insert Locknuts Assortment Box (150pcs)",
        search_term="M3 M4 M5 M6 M8 nylon lock nut assortment kit",
        url="https://www.aliexpress.com/item/1005010425227334.html",
        tier="Choice",
        qty_stick=3,
        qty_dash=8,
        pack_size=150,
        pack_price_cad=13.78,
        extra_ship_cad=0.0,
        tag="SHARED + FLAGGED KIT",
        highlight="blue",
        notes="FLAGGED KIT (SHARED Sticks+Dash): 1 box covers 1-4+ sticks + dashboards. See Tab 4 Sec C for exact M3 & M5 DIN 985 counts.",
    ),
    AliExpressItem(
        cart_no=34,
        scope="Stick",
        category="Fasteners",
        name="PTFE Flat Washer M3 (3x7x1mm, 10pcs/lot)",
        search_term="M3 PTFE flat washer 3x7x1mm",
        url="https://www.aliexpress.com/item/1005006053896111.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=4.42,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Sticks",
        highlight="amber",
        notes="Where used: low-friction M3 trigger/roller spacers (2/stick). 1 pack covers 1, 2, AND 4 sticks.",
    ),
    AliExpressItem(
        cart_no=35,
        scope="Stick",
        category="Fasteners",
        name="PTFE Flat Washer M4 (4x9x1mm, 10pcs/lot)",
        search_term="M4 PTFE flat washer 4x9x1mm",
        url="https://www.aliexpress.com/item/1005006053896111.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=4.61,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Sticks",
        highlight="amber",
        notes="Where used: low-friction M4 gimbal/damper spacers (2/stick). 1 pack covers 1, 2, AND 4 sticks.",
    ),
    AliExpressItem(
        cart_no=36,
        scope="Shared",
        category="Fasteners",
        name="PTFE Flat Washer M5 (5x10x1mm, 10pcs/lot)",
        search_term="M5 PTFE flat washer 5x10x1mm",
        url="https://www.aliexpress.com/item/1005006053896111.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=2,
        pack_size=10,
        pack_price_cad=4.72,
        extra_ship_cad=0.0,
        tag="SHARED: 1 pack / 1 Rig",
        highlight="amber",
        notes="Where used: M5 cam_arm pivot + console friction hinge spacers (2/S, 2/D). 1 pack covers 1 Rig (6 used); 2 Rigs (12) = 2 packs.",
    ),
    AliExpressItem(
        cart_no=37,
        scope="Dashboard",
        category="Hardware",
        name="Self-Adhesive Silicone Rubber Feet (10x3mm, 50pcs/lot)",
        search_term="10x3mm self adhesive silicone rubber feet",
        url="https://www.aliexpress.com/item/1005006832476105.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=4,
        pack_size=50,
        pack_price_cad=4.41,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-12 Dash",
        highlight="amber",
        notes="Where used: 4 corner recesses (<=16mm OD) under 324x140mm console_housing. 1 pack covers 1 AND 2 dashboards.",
    ),
    AliExpressItem(
        cart_no=38,
        scope="Shared",
        category="Hardware",
        name="Nylon Cable Zip Ties (2.5x100mm, 100pcs/lot)",
        search_term="2.5x100mm nylon cable zip ties",
        url="https://www.aliexpress.com/item/4000025524968.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=6,
        pack_size=100,
        pack_price_cad=3.86,
        extra_ship_cad=0.0,
        tag="SHARED: 1 pack / ALL",
        highlight="amber",
        notes="Where used: DevKitC-1 in console_devkit_cradle (4 slots) + gimbal harness wire dressing. 1 pack covers ALL 4 sticks + 2 dashboards.",
    ),
)


SHARED_LOCAL_ITEMS: tuple[SharedLocalItem, ...] = (
    SharedLocalItem(
        ref="LOC-SH01",
        category="Fasteners (Shared Local)",
        name="M3 x 6 mm Socket Head Cap Screw (SHCS), Stainless",
        search_term="M3x6mm socket head cap screw stainless",
        tier="Local / Hardware Store",
        qty_stick=4,
        qty_dash=20,
        pack_size=50,
        pack_price_cad=3.50,
        extra_ship_cad=0.0,
        tag="SHARED LOCAL: 1 pk = 1 Rig",
        notes="Where used: main_controller standoffs (4/S, 4/D), left/center/right console faceplates (14/D), rear I/O bay (2/D)",
    ),
    SharedLocalItem(
        ref="LOC-SH02",
        category="Fasteners (Shared Local)",
        name="M3 x 8 mm Countersunk (Flat Head) Screw, Stainless",
        search_term="M3x8mm countersunk flat head screw stainless",
        tier="Local / Hardware Store",
        qty_stick=4,
        qty_dash=8,
        pack_size=50,
        pack_price_cad=3.50,
        extra_ship_cad=0.0,
        tag="SHARED LOCAL: 1 pk = 2 Rigs",
        notes="Where used: top dust cover / housing lid corners (4/S), lid back cover + rear I/O lower bosses (8/D)",
    ),
    SharedLocalItem(
        ref="LOC-SH03",
        category="Fasteners (Shared Local)",
        name="M3 x 10 mm Socket Head Cap Screw (SHCS), Stainless (Non-Magnet Zone)",
        search_term="M3x10mm socket head cap screw stainless",
        tier="Local / Hardware Store",
        qty_stick=6,
        qty_dash=4,
        pack_size=50,
        pack_price_cad=3.50,
        extra_ship_cad=0.0,
        tag="SHARED LOCAL: 1 pk = 2 Rigs",
        notes="Where used: grip clamshell halves & shaft flange (6/S), 7\" screen clamp bars (4/D)",
    ),
    SharedLocalItem(
        ref="LOC-SH04",
        category="Fasteners (Shared Local)",
        name="M4 x 10 mm Socket Head Cap Screw (SHCS), Stainless",
        search_term="M4x10mm socket head cap screw stainless",
        tier="Local / Hardware Store",
        qty_stick=4,
        qty_dash=2,
        pack_size=25,
        pack_price_cad=3.50,
        extra_ship_cad=0.0,
        tag="SHARED LOCAL: 1 pk = 2 Rigs",
        notes="Where used: gimbal spring anchor posts & holster rail (4/S), desk-edge clamp lip (2/D)",
    ),
)


ALT_REF_ITEMS: tuple[AltRefItem, ...] = (
    AltRefItem(
        ref="ALT-INS-M3",
        replaces="AE-28 (400pc Kit)",
        name="M3 x 4 mm Brass Heat-Set Insert",
        search_term="M3x4mm brass heat set threaded insert knurled",
        source="Local / Amazon / AE",
        qty_stick=14,
        qty_dash=30,
        pack_size=100,
        pack_price_cad=4.50,
        notes="Where used: grip pods, housing, lid, cradle, faceplates, rear I/O. Reference only — NOT summed (covered by AE-28).",
    ),
    AltRefItem(
        ref="ALT-INS-M4",
        replaces="AE-28 (400pc Kit)",
        name="M4 x 6 mm Brass Heat-Set Insert",
        search_term="M4x6mm brass heat set threaded insert knurled",
        source="Local / Amazon / AE",
        qty_stick=11,
        qty_dash=6,
        pack_size=50,
        pack_price_cad=4.50,
        notes="Where used: gimbal base mounts (60.1/75/90mm) & spring anchors (11/S), console base & desk clamp (6/D). Reference only.",
    ),
    AltRefItem(
        ref="ALT-INS-M5",
        replaces="AE-28 (400pc Kit)",
        name="M5 x 8 mm Brass Heat-Set Insert",
        search_term="M5x8mm brass heat set threaded insert knurled",
        source="Local / Amazon / AE",
        qty_stick=0,
        qty_dash=2,
        pack_size=20,
        pack_price_cad=4.00,
        notes="Where used: console lower friction hinge seats (2/D). Reference only — NOT summed (covered by AE-28).",
    ),
    AltRefItem(
        ref="ALT-INS-M6",
        replaces="AE-28 (400pc Kit)",
        name="M6 x 10 mm Brass Heat-Set Insert",
        search_term="M6x10mm brass heat set threaded insert knurled",
        source="Local / Amazon / AE",
        qty_stick=0,
        qty_dash=1,
        pack_size=20,
        pack_price_cad=4.00,
        notes="Where used: console under-desk anti-slide clamp nut seat (1/D). Reference only — NOT summed (covered by AE-28).",
    ),
    AltRefItem(
        ref="ALT-NYL-M3",
        replaces="AE-33 (150pc Box)",
        name="M3 Nylon Insert Locknut DIN 985, Stainless",
        search_term="M3 nylon insert locknut DIN 985 stainless",
        source="Local / Hardware Store",
        qty_stick=1,
        qty_dash=0,
        pack_size=25,
        pack_price_cad=2.50,
        notes="Where used: index_trigger M3x20 axle locknut (1/S). Reference only — NOT summed (covered by AE-33).",
    ),
    AltRefItem(
        ref="ALT-NYL-M5",
        replaces="AE-33 (150pc Box)",
        name="M5 Nylon Insert Locknut DIN 985, Stainless",
        search_term="M5 nylon insert locknut DIN 985 stainless",
        source="Local / Hardware Store",
        qty_stick=4,
        qty_dash=4,
        pack_size=25,
        pack_price_cad=3.50,
        notes="Where used: 2x cam_arm pivots + 2x 625-2RS followers (4/S), upper friction hinge knuckles (4/D). Reference only.",
    ),
    AltRefItem(
        ref="ALT-M8-LOC",
        replaces="AE-32 (C$7.29 Lot)",
        name="M8 x 35 mm Hex Head Bolt + M8 Hex Nut (Local)",
        search_term="M8x35mm hex bolt and nut stainless",
        source="Local / Hardware Store",
        qty_stick=2,
        qty_dash=0,
        pack_size=1,
        pack_price_cad=1.50,
        notes="Where used: cam_hub_coupler + cam plate clamp through F608-2RS (2/S). Local hardware alternative saves ~C$4.29 vs AE-32.",
    ),
)


# Palette & styles
NAVY_FILL = PatternFill("solid", fgColor="1E293B")
SUBHEADER_FILL = PatternFill("solid", fgColor="334155")
TRACK_HEADER_FILL = PatternFill("solid", fgColor="0F766E")
SECTION_FILL = PatternFill("solid", fgColor="E2E8F0")
AMBER_FILL = PatternFill("solid", fgColor="FFF3CD")
RED_FILL = PatternFill("solid", fgColor="FDE8E8")
BLUE_FILL = PatternFill("solid", fgColor="EBF5FF")
GREEN_FILL = PatternFill("solid", fgColor="E8F5E9")
ZEBRA_FILL = PatternFill("solid", fgColor="F8FAFC")
WHITE_FILL = PatternFill("solid", fgColor="FFFFFF")
INPUT_FILL = PatternFill("solid", fgColor="FAFAFA")
MIRROR_FILL = PatternFill("solid", fgColor="F1F5F9")

TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="E2E8F0")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
SECTION_FONT = Font(name="Calibri", size=10, bold=True, color="0F172A")
BODY_FONT = Font(name="Calibri", size=10, color="0F172A")
SEARCH_FONT = Font(name="Consolas", size=9, color="0F172A")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="0F172A")
LINK_FONT = Font(name="Calibri", size=10, underline="single", color="0369A1")
TAG_AMBER_FONT = Font(name="Calibri", size=9, bold=True, color="92400E")
TAG_BLUE_FONT = Font(name="Calibri", size=9, bold=True, color="1E40AF")
TAG_RED_FONT = Font(name="Calibri", size=9, bold=True, color="991B1B")
TAG_MUTED_FONT = Font(name="Calibri", size=9, color="475569")

THIN_SIDE = Side(style="thin", color="CBD5E1")
MED_BOTTOM = Side(style="medium", color="475569")
TOP_THIN_BOTTOM_DOUBLE = Border(top=THIN_SIDE, bottom=Side(style="double", color="0F172A"), left=THIN_SIDE, right=THIN_SIDE)
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
TOTAL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=Side(style="thin", color="475569"), bottom=MED_BOTTOM)

CAD_FMT = '"C$"#,##0.00'
INT_FMT = "#,##0"
PCT_FMT = "0.0%"

ALIGN_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center", wrap_text=True)

TRACKING_HEADERS = [
    "Purchased?",
    "Actual Source / Vendor",
    "Qty Ordered",
    "Actual Cost (CAD)",
    "Invoice / Order Attachment",
]


def style_banner(ws, max_col: int, title: str, subtitle: str) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    c1 = ws.cell(row=1, column=1, value=title)
    c1.font = TITLE_FONT
    c1.fill = NAVY_FILL
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    c2 = ws.cell(row=2, column=1, value=subtitle)
    c2.font = SUBTITLE_FONT
    c2.fill = SUBHEADER_FILL
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 8


def style_section_bar(ws, row: int, max_col: int, text: str, fill: PatternFill = SECTION_FILL) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=max_col)
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = SECTION_FONT
    cell.fill = fill
    cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    for col in range(1, max_col + 1):
        ws.cell(row=row, column=col).border = CELL_BORDER
        ws.cell(row=row, column=col).fill = fill
    ws.row_dimensions[row].height = 22


def set_col_widths(ws, widths: dict[int, float]) -> None:
    for col_idx, width in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width


def row_fill_for_highlight(highlight: str, idx: int) -> PatternFill:
    if highlight == "amber":
        return AMBER_FILL
    if highlight == "blue":
        return BLUE_FILL
    if highlight == "red":
        return RED_FILL
    if highlight == "green":
        return GREEN_FILL
    return ZEBRA_FILL if idx % 2 == 1 else WHITE_FILL


def tag_font_for_highlight(highlight: str) -> Font:
    if highlight == "amber":
        return TAG_AMBER_FONT
    if highlight == "blue":
        return TAG_BLUE_FONT
    if highlight == "red":
        return TAG_RED_FONT
    return TAG_MUTED_FONT


def write_editable_tracking_cells(ws, row: int, start_col: int) -> None:
    """Write the 5 editable purchase-tracking cells starting at start_col."""
    specs = [
        (False, ALIGN_CENTER, None, BODY_FONT),
        (None, ALIGN_LEFT, None, BODY_FONT),
        (None, ALIGN_RIGHT, INT_FMT, BODY_FONT),
        (None, ALIGN_RIGHT, CAD_FMT, BODY_FONT),
        (None, ALIGN_LEFT, None, BODY_FONT),
    ]
    for offset, (val, align, num_fmt, font) in enumerate(specs):
        c = ws.cell(row=row, column=start_col + offset, value=val)
        c.fill = INPUT_FILL
        c.border = CELL_BORDER
        c.alignment = align
        c.font = font
        if num_fmt:
            c.number_format = num_fmt


def write_mirrored_tracking_cells(
    ws,
    row: int,
    start_col: int,
    src_sheet: str,
    src_row: int,
    src_start_col: int,
) -> None:
    """Write 5 formula-linked purchase-tracking cells mirroring a canonical row."""
    src_cols = [get_column_letter(src_start_col + i) for i in range(5)]
    formulas = [
        f"={src_sheet}!{src_cols[0]}{src_row}",
        f'=IF({src_sheet}!{src_cols[1]}{src_row}="","",{src_sheet}!{src_cols[1]}{src_row})',
        f'=IF({src_sheet}!{src_cols[2]}{src_row}="","",{src_sheet}!{src_cols[2]}{src_row})',
        f'=IF({src_sheet}!{src_cols[3]}{src_row}="","",{src_sheet}!{src_cols[3]}{src_row})',
        f'=IF({src_sheet}!{src_cols[4]}{src_row}="","",{src_sheet}!{src_cols[4]}{src_row})',
    ]
    specs = [
        (ALIGN_CENTER, None),
        (ALIGN_LEFT, None),
        (ALIGN_RIGHT, INT_FMT),
        (ALIGN_RIGHT, CAD_FMT),
        (ALIGN_LEFT, None),
    ]
    for offset, (f_str, (align, num_fmt)) in enumerate(zip(formulas, specs)):
        c = ws.cell(row=row, column=start_col + offset, value=f_str)
        c.fill = MIRROR_FILL
        c.border = CELL_BORDER
        c.alignment = align
        c.font = TAG_MUTED_FONT if offset > 0 else BODY_FONT
        if num_fmt:
            c.number_format = num_fmt


def apply_tracking_col_widths(widths: dict[int, float], start_col: int) -> dict[int, float]:
    widths[start_col + 0] = 12  # Purchased?
    widths[start_col + 1] = 22  # Actual Source / Vendor
    widths[start_col + 2] = 12  # Qty Ordered
    widths[start_col + 3] = 16  # Actual Cost (CAD)
    widths[start_col + 4] = 32  # Invoice / Order Attachment
    return widths


def build_shared_bulk_cart_ref(wb: Workbook) -> dict:
    """Build Tab 4: 'Shared Bulk & Cart Ref' and return row mapping metadata."""
    ws = wb.create_sheet("Shared Bulk & Cart Ref")
    ws.views.sheetView[0].showGridLines = True
    track_start_col = 26  # Z..AD
    max_col = 30  # A..AD
    style_banner(
        ws,
        max_col,
        "HEAVYSIM COCKPIT — VERIFIED ALIEXPRESS CART MASTER & SHARED HARDWARE (CAD, DEC 2026)",
        "Single source of truth: 38 AliExpress cart lines (Sec A), Shared Local Screws (Sec B), Non-Summed Alt Ref (Sec C), & Bulk Spotlight (Sec D). Shared items track purchases here.",
    )

    headers = [
        "Cart / Ref #",
        "Scope",
        "Category",
        "Item Name & Commercial Specification",
        "Search Term",
        "Tier / Source",
        "Link / Reference",
        "Qty / Stick",
        "Qty / Dash",
        "Pack Size",
        "Pack Price",
        "Extra Ship",
        "1-Rig Qty\n(2S+1D)",
        "1-Rig\nPacks",
        "1-Rig Cost\n(2S+1D)",
        "2-Rig Qty\n(4S+2D)",
        "2-Rig\nPacks",
        "2-Rig Cost\n(4S+2D)",
        "1-Stick\nCost",
        "2-Stick\nCost",
        "4-Stick\nCost",
        "1-Dash\nCost",
        "2-Dash\nCost",
        "Bulk / Shared Tag",
        "Notes / Where Used & Sourcing Guidance",
        *TRACKING_HEADERS,
    ]
    header_row = 4
    for col_idx, h in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = TRACK_HEADER_FILL if col_idx >= track_start_col else NAVY_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.row_dimensions[header_row].height = 30
    ws.freeze_panes = "A5"  # Freeze rows 1..4 only (zero column-freeze vs banner-merge conflict)

    r = 5
    style_section_bar(ws, r, max_col, "SECTION A — VERIFIED ALIEXPRESS CART MASTER (38 Verified Cart Lines)")
    r += 1

    cart_row_map: dict[int, int] = {}
    ae_start_row = r
    for idx, item in enumerate(ALIEXPRESS_ITEMS):
        cart_row_map[item.cart_no] = r
        fill = row_fill_for_highlight(item.highlight, idx)
        values = [
            item.cart_no,
            item.scope,
            item.category,
            item.name,
            item.search_term,
            item.tier,
            f'=HYPERLINK("{item.url}", "Open AliExpress")',
            item.qty_stick,
            item.qty_dash,
            item.pack_size,
            item.pack_price_cad,
            item.extra_ship_cad,
            f"=H{r}*2+I{r}*1",
            f"=CEILING(M{r}/J{r},1)",
            f"=IF(N{r}>0,N{r}*K{r}+L{r},0)",
            f"=H{r}*4+I{r}*2",
            f"=CEILING(P{r}/J{r},1)",
            f"=IF(Q{r}>0,Q{r}*K{r}+L{r},0)",
            f"=IF(CEILING(H{r}/J{r},1)>0,CEILING(H{r}/J{r},1)*K{r}+L{r},0)",
            f"=IF(CEILING((H{r}*2)/J{r},1)>0,CEILING((H{r}*2)/J{r},1)*K{r}+L{r},0)",
            f"=IF(CEILING((H{r}*4)/J{r},1)>0,CEILING((H{r}*4)/J{r},1)*K{r}+L{r},0)",
            f"=IF(CEILING(I{r}/J{r},1)>0,CEILING(I{r}/J{r},1)*K{r}+L{r},0)",
            f"=IF(CEILING((I{r}*2)/J{r},1)>0,CEILING((I{r}*2)/J{r},1)*K{r}+L{r},0)",
            item.tag,
            item.notes,
        ]
        for col_idx, val in enumerate(values, start=1):
            c = ws.cell(row=r, column=col_idx, value=val)
            c.fill = fill
            c.border = CELL_BORDER
            if col_idx == 7:
                c.font = LINK_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx == 5:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx == 24:
                c.font = tag_font_for_highlight(item.highlight)
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 2, 6):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (8, 9, 10, 13, 14, 16, 17):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (11, 12, 15, 18, 19, 20, 21, 22, 23):
                c.font = BOLD_FONT if col_idx in (15, 18) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        # Shared AE items are editable here; Stick-Only & Dash-Only AE items will be formula-linked after Tabs 2 & 3 are built
        if item.scope == "Shared":
            write_editable_tracking_cells(ws, r, track_start_col)
        ws.row_dimensions[r].height = 28
        r += 1

    ae_end_row = r - 1

    # Section A Summary rows
    ae_tot_row = r
    ws.cell(row=ae_tot_row, column=4, value="TOTAL — ALL 38 VERIFIED ALIEXPRESS CART LINES").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        c = ws.cell(row=ae_tot_row, column=col_idx)
        c.fill = GREEN_FILL
        c.border = TOP_THIN_BOTTOM_DOUBLE
    for col_idx in (14, 17):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=ae_tot_row, column=col_idx, value=f"=SUM({col_let}{ae_start_row}:{col_let}{ae_end_row})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = INT_FMT
    for col_idx in (15, 18, 19, 20, 21, 22, 23, track_start_col + 3):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=ae_tot_row, column=col_idx, value=f"=SUM({col_let}{ae_start_row}:{col_let}{ae_end_row})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[ae_tot_row].height = 24
    r += 1

    scope_rows = [
        ("Subtotal — Stick-Only AliExpress Lines (18 lines)", "Stick", ZEBRA_FILL, "ae_stick_row"),
        ("Subtotal — Dashboard-Only AliExpress Lines (16 lines)", "Dashboard", WHITE_FILL, "ae_dash_row"),
        ("Subtotal — Shared Sticks+Dashboard AliExpress Lines (4 lines)", "Shared", AMBER_FILL, "ae_shared_row"),
    ]
    scope_row_refs: dict[str, int] = {}
    for label, scope_val, s_fill, key in scope_rows:
        ws.cell(row=r, column=4, value=label).font = BOLD_FONT
        for col_idx in range(1, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = s_fill
            ws.cell(row=r, column=col_idx).border = CELL_BORDER
        for col_idx in (15, 18, 19, 20, 21, 22, 23, track_start_col + 3):
            col_let = get_column_letter(col_idx)
            c = ws.cell(
                row=r,
                column=col_idx,
                value=f'=SUMIF($B${ae_start_row}:$B${ae_end_row},"{scope_val}",{col_let}${ae_start_row}:{col_let}${ae_end_row})',
            )
            c.font = BOLD_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
        ws.row_dimensions[r].height = 21
        scope_row_refs[key] = r
        r += 1

    note_row = r
    ws.merge_cells(start_row=note_row, start_column=1, end_row=note_row, end_column=max_col)
    nc = ws.cell(
        row=note_row,
        column=1,
        value=(
            "CART RECONCILIATION NOTE: Exact formula sum of all 38 verified AliExpress lines for 1 Rig (2 Sticks + 1 Dash) = C$439.49 "
            "(C$432.85 product + C$6.64 shipping on Item #11). Earlier cart snapshot was C$445.69 (C$6.20 FX/Choice listing variance across live CAD items)."
        ),
    )
    nc.font = TAG_AMBER_FONT
    nc.fill = AMBER_FILL
    nc.alignment = ALIGN_LEFT
    ws.row_dimensions[note_row].height = 24
    r += 2

    # Section B: Shared Local Screws (Editable purchase-tracking lives here; linked to Tabs 2 & 3)
    style_section_bar(
        ws,
        r,
        max_col,
        "SECTION B — SHARED LOCAL SCREWS (Used by BOTH Sticks & Dashboard — Editable Purchase Tracking Lives Here, Linked to Tabs 2 & 3)",
        AMBER_FILL,
    )
    r += 1
    shared_local_row_map: dict[str, int] = {}
    sh_start = r
    for item in SHARED_LOCAL_ITEMS:
        shared_local_row_map[item.ref] = r
        values = [
            item.ref,
            "Shared Local",
            item.category,
            item.name,
            item.search_term,
            item.tier,
            "Needs Manual Pick",
            item.qty_stick,
            item.qty_dash,
            item.pack_size,
            item.pack_price_cad,
            item.extra_ship_cad,
            f"=H{r}*2+I{r}*1",
            f"=CEILING(M{r}/J{r},1)",
            f"=IF(N{r}>0,N{r}*K{r}+L{r},0)",
            f"=H{r}*4+I{r}*2",
            f"=CEILING(P{r}/J{r},1)",
            f"=IF(Q{r}>0,Q{r}*K{r}+L{r},0)",
            f"=IF(CEILING(H{r}/J{r},1)>0,CEILING(H{r}/J{r},1)*K{r}+L{r},0)",
            f"=IF(CEILING((H{r}*2)/J{r},1)>0,CEILING((H{r}*2)/J{r},1)*K{r}+L{r},0)",
            f"=IF(CEILING((H{r}*4)/J{r},1)>0,CEILING((H{r}*4)/J{r},1)*K{r}+L{r},0)",
            f"=IF(CEILING(I{r}/J{r},1)>0,CEILING(I{r}/J{r},1)*K{r}+L{r},0)",
            f"=IF(CEILING((I{r}*2)/J{r},1)>0,CEILING((I{r}*2)/J{r},1)*K{r}+L{r},0)",
            item.tag,
            item.notes,
        ]
        for col_idx, val in enumerate(values, start=1):
            c = ws.cell(row=r, column=col_idx, value=val)
            c.fill = AMBER_FILL
            c.border = CELL_BORDER
            if col_idx == 5:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx == 24:
                c.font = TAG_AMBER_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 2, 6, 7):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (8, 9, 10, 13, 14, 16, 17):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (11, 12, 15, 18, 19, 20, 21, 22, 23):
                c.font = BOLD_FONT if col_idx in (15, 18) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        write_editable_tracking_cells(ws, r, track_start_col)
        ws.row_dimensions[r].height = 28
        r += 1
    sh_end = r - 1

    sh_tot_row = r
    ws.cell(row=sh_tot_row, column=4, value="SUBTOTAL — SHARED LOCAL SCREWS (4 SKUs, Deduplicated Across Sticks + Dash)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=sh_tot_row, column=col_idx).fill = GREEN_FILL
        ws.cell(row=sh_tot_row, column=col_idx).border = TOP_THIN_BOTTOM_DOUBLE
    for col_idx in (14, 17):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=sh_tot_row, column=col_idx, value=f"=SUM({col_let}{sh_start}:{col_let}{sh_end})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = INT_FMT
    for col_idx in (15, 18, 19, 20, 21, 22, 23, track_start_col + 3):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=sh_tot_row, column=col_idx, value=f"=SUM({col_let}{sh_start}:{col_let}{sh_end})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[sh_tot_row].height = 24
    r += 2

    # Section C: Non-Summed Alternative Reference Table (individual packs vs flagged AE-28, AE-33, AE-32)
    alt_max_col = 16
    style_section_bar(
        ws,
        r,
        alt_max_col,
        "SECTION C — NON-SUMMED ALTERNATIVE REFERENCE TABLE (Individual 1-Size Packs vs Flagged AE-28, AE-33 Kits & AE-32 M8x35 — NOT Added to Totals)",
        BLUE_FILL,
    )
    r += 1
    alt_headers = [
        "Alt Ref #",
        "Replaces",
        "Category",
        "Individual Commercial SKU",
        "Search Term",
        "Source",
        "Qty / Stick",
        "Qty / Dash",
        "Est. Pack Size",
        "Est. Pack Price",
        "1-Rig Qty\n(2S+1D)",
        "1-Rig\nPacks",
        "Est. 1-Rig\nCost",
        "2-Rig Qty\n(4S+2D)",
        "Est. 2-Rig\nCost",
        "Notes / Where Used (NOT SUMMED IN TOTALS)",
    ]
    for col_idx, h in enumerate(alt_headers, start=1):
        c = ws.cell(row=r, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = SUBHEADER_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.row_dimensions[r].height = 28
    r += 1

    for alt in ALT_REF_ITEMS:
        vals = [
            alt.ref,
            alt.replaces,
            "Alt Reference",
            alt.name,
            alt.search_term,
            alt.source,
            alt.qty_stick,
            alt.qty_dash,
            alt.pack_size,
            alt.pack_price_cad,
            f"=G{r}*2+H{r}*1",
            f"=CEILING(K{r}/I{r},1)",
            f"=L{r}*J{r}",
            f"=G{r}*4+H{r}*2",
            f"=CEILING(N{r}/I{r},1)*J{r}",
            alt.notes,
        ]
        for col_idx, val in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=val)
            c.fill = BLUE_FILL
            c.border = CELL_BORDER
            if col_idx == 5:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx in (1, 2, 3, 6):
                c.font = TAG_BLUE_FONT if col_idx == 2 else BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (7, 8, 9, 11, 12, 14):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (10, 13, 15):
                c.font = BOLD_FONT if col_idx in (13, 15) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        ws.row_dimensions[r].height = 28
        r += 1
    r += 1

    # Section D: Shared & Bulk-Pack Savings Spotlight (references Section A rows)
    t2_sec = r
    style_section_bar(
        ws,
        t2_sec,
        14,
        "SECTION D — SHARED & BULK-PACK SAVINGS SPOTLIGHT (AliExpress Items Where 1 Pack Covers Multiple Units or Sticks + Dashboard)",
        AMBER_FILL,
    )
    t2_hdr = t2_sec + 1
    t2_headers = [
        "Cart #",
        "Scope",
        "Category",
        "Item Name",
        "Pack Size",
        "Pack Price",
        "1-Rig Needed",
        "1-Rig Packs",
        "1-Rig Leftover",
        "2-Rig Needed",
        "2-Rig Packs",
        "2-Rig Leftover",
        "Cost/Used Pc @2R",
        "Bulk / Shared Advantage",
    ]
    for col_idx, h in enumerate(t2_headers, start=1):
        c = ws.cell(row=t2_hdr, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = SUBHEADER_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.row_dimensions[t2_hdr].height = 26

    bulk_items = [it for it in ALIEXPRESS_ITEMS if it.highlight in ("amber", "blue")]
    for b_idx, item in enumerate(bulk_items):
        br = t2_hdr + 1 + b_idx
        src = cart_row_map[item.cart_no]
        fill = BLUE_FILL if item.highlight == "blue" else AMBER_FILL
        vals = [
            f"=A{src}",
            f"=B{src}",
            f"=C{src}",
            f"=D{src}",
            f"=J{src}",
            f"=K{src}",
            f"=M{src}",
            f"=N{src}",
            f"=N{src}*J{src}-M{src}",
            f"=P{src}",
            f"=Q{src}",
            f"=Q{src}*J{src}-P{src}",
            f"=R{src}/(H{src}*4+I{src}*2)",
            f"=Y{src}",
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=br, column=col_idx, value=v)
            c.fill = fill
            c.border = CELL_BORDER
            if col_idx in (1, 2):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (5, 7, 8, 9, 10, 11, 12):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (6, 13):
                c.font = BOLD_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        ws.row_dimensions[br].height = 24

    widths = apply_tracking_col_widths(
        {
            1: 12,
            2: 14,
            3: 22,
            4: 48,
            5: 44,
            6: 19,
            7: 17,
            8: 10,
            9: 10,
            10: 10,
            11: 12,
            12: 11,
            13: 11,
            14: 9,
            15: 13,
            16: 11,
            17: 9,
            18: 13,
            19: 12,
            20: 12,
            21: 12,
            22: 12,
            23: 12,
            24: 25,
            25: 56,
        },
        track_start_col,
    )
    set_col_widths(ws, widths)
    return {
        "ws": ws,
        "track_start_col": track_start_col,
        "cart_rows": cart_row_map,
        "ae_start_row": ae_start_row,
        "ae_end_row": ae_end_row,
        "ae_tot_row": ae_tot_row,
        "ae_stick_row": scope_row_refs["ae_stick_row"],
        "ae_dash_row": scope_row_refs["ae_dash_row"],
        "ae_shared_row": scope_row_refs["ae_shared_row"],
        "shared_local_rows": shared_local_row_map,
        "sh_start_row": sh_start,
        "sh_end_row": sh_end,
        "shared_local_tot_row": sh_tot_row,
    }


def build_joysticks_bom(wb: Workbook, cart_info: dict) -> dict:
    """Build Tab 2: 'Joysticks BOM (1-2-4 Sticks)' and return key row indices."""
    ws = wb.create_sheet("Joysticks BOM (1-2-4 Sticks)")
    ws.views.sheetView[0].showGridLines = True
    track_start_col = 22  # V..Z
    max_col = 26  # A..Z
    style_banner(
        ws,
        max_col,
        "HEAVYSIM COCKPIT — JOYSTICKS BOM (1, 2, AND 4 STICKS)",
        "1-SKU-per-row procurement spec w/ live Purchase Tracking (Cols V-Z). Shared items link from 'Shared Bulk & Cart Ref'. Choose 1 Print Tier + optional 21700 battery.",
    )

    headers = [
        "Ref #",
        "Category",
        "Item & Commercial Specification",
        "Search Term",
        "Source / Tier",
        "Link / Reference",
        "Qty / Stick",
        "Pack Size",
        "Pack / Batch Price",
        "Extra Ship",
        "1S Qty",
        "1S Packs",
        "1S Cost",
        "2S Qty",
        "2S Packs",
        "2S Cost",
        "4S Qty",
        "4S Packs",
        "4S Cost",
        "Tag / Status",
        "Notes / Where Used & Sourcing Guidance",
        *TRACKING_HEADERS,
    ]
    hdr_row = 4
    for col_idx, h in enumerate(headers, start=1):
        c = ws.cell(row=hdr_row, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = TRACK_HEADER_FILL if col_idx >= track_start_col else NAVY_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.row_dimensions[hdr_row].height = 28
    ws.freeze_panes = "A5"  # Freeze rows 1..4 only (Google Sheets safe)

    cart_row_map: dict[int, int] = cart_info["cart_rows"]
    shared_local_rows: dict[str, int] = cart_info["shared_local_rows"]
    tab4_track_col: int = cart_info["track_start_col"]
    refs: dict = {"track_start_col": track_start_col, "ae_rows": {}}
    r = 5

    def write_ali_rows(
        items: list[AliExpressItem],
        section_label: str,
        sub_key: str,
        sub_label: str,
        is_shared: bool,
    ) -> tuple[int, int]:
        nonlocal r
        style_section_bar(ws, r, max_col, section_label)
        r += 1
        sec_start = r
        for idx, item in enumerate(items):
            src = cart_row_map[item.cart_no]
            refs["ae_rows"][item.cart_no] = r
            fill = row_fill_for_highlight(item.highlight, idx)
            vals = [
                f"AE-{item.cart_no:02d}",
                item.category,
                f"='Shared Bulk & Cart Ref'!D{src}",
                f"='Shared Bulk & Cart Ref'!E{src}",
                f"='Shared Bulk & Cart Ref'!F{src}",
                f'=HYPERLINK("{item.url}", "Open AliExpress")',
                f"='Shared Bulk & Cart Ref'!H{src}",
                f"='Shared Bulk & Cart Ref'!J{src}",
                f"='Shared Bulk & Cart Ref'!K{src}",
                f"='Shared Bulk & Cart Ref'!L{src}",
                f"=G{r}*1",
                f"=CEILING(K{r}/H{r},1)",
                f"=IF(L{r}>0,L{r}*I{r}+J{r},0)",
                f"=G{r}*2",
                f"=CEILING(N{r}/H{r},1)",
                f"=IF(O{r}>0,O{r}*I{r}+J{r},0)",
                f"=G{r}*4",
                f"=CEILING(Q{r}/H{r},1)",
                f"=IF(R{r}>0,R{r}*I{r}+J{r},0)",
                item.tag,
                item.notes,
            ]
            for col_idx, v in enumerate(vals, start=1):
                c = ws.cell(row=r, column=col_idx, value=v)
                c.fill = fill
                c.border = CELL_BORDER
                if col_idx == 6:
                    c.font = LINK_FONT
                    c.alignment = ALIGN_CENTER
                elif col_idx == 4:
                    c.font = SEARCH_FONT
                    c.alignment = ALIGN_LEFT
                elif col_idx == 20:
                    c.font = tag_font_for_highlight(item.highlight)
                    c.alignment = ALIGN_CENTER
                elif col_idx in (1, 5):
                    c.font = BODY_FONT
                    c.alignment = ALIGN_CENTER
                elif col_idx in (7, 8, 11, 12, 14, 15, 17, 18):
                    c.font = BODY_FONT
                    c.alignment = ALIGN_RIGHT
                    c.number_format = INT_FMT
                elif col_idx in (9, 10, 13, 16, 19):
                    c.font = BOLD_FONT if col_idx in (13, 16, 19) else BODY_FONT
                    c.alignment = ALIGN_RIGHT
                    c.number_format = CAD_FMT
                else:
                    c.font = BODY_FONT
                    c.alignment = ALIGN_LEFT
            if is_shared:
                write_mirrored_tracking_cells(ws, r, track_start_col, "'Shared Bulk & Cart Ref'", src, tab4_track_col)
            else:
                write_editable_tracking_cells(ws, r, track_start_col)
            ws.row_dimensions[r].height = 28
            r += 1
        sec_end = r - 1
        ws.cell(row=r, column=3, value=sub_label).font = BOLD_FONT
        for col_idx in range(1, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = GREEN_FILL
            ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
        for col_idx in (13, 16, 19, track_start_col + 3):
            col_let = get_column_letter(col_idx)
            c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{sec_start}:{col_let}{sec_end})")
            c.font = BOLD_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
        ws.row_dimensions[r].height = 22
        refs[sub_key] = r
        r += 1
        return sec_start, sec_end

    stick_ali = [it for it in ALIEXPRESS_ITEMS if it.scope == "Stick"]
    shared_ali = [it for it in ALIEXPRESS_ITEMS if it.scope == "Shared"]

    s1_start, s1_end = write_ali_rows(
        stick_ali,
        "SECTION 1 — ALIEXPRESS STICK-SPECIFIC PARTS (18 Verified Cart Lines)",
        "ae_stick_sub",
        "Subtotal — AliExpress Stick-Specific Parts",
        is_shared=False,
    )
    refs["s1_range"] = (s1_start, s1_end)

    write_ali_rows(
        shared_ali,
        "SECTION 2 — ALIEXPRESS SHARED PARTS (Tracked on Tab 4 — Mirrored Here, Deduplicated in Rig Summary)",
        "ae_shared_sub",
        "Subtotal — AliExpress Shared Parts (Standalone Sticks View)",
        is_shared=True,
    )

    # Section 3: JLCPCB Custom PCBAs
    style_section_bar(ws, r, max_col, "SECTION 3 — JLCPCB CUSTOM PCBAs (Sticks Only; Dashboards Use Off-the-Shelf DevKitC-1)")
    r += 1
    pcb_start = r
    pcb_rows = [
        (
            "PCB-01",
            "PCBA (JLCPCB)",
            "main_controller (70x50mm Standard Turnkey, ESP32-S3-N8R8 + SN74LV1T34 + SK6812-B)",
            "pcb/main_controller/jlcpcb/ (JLCPCB Standard SMT)",
            "JLCPCB Standard",
            "pcb/main_controller/jlcpcb/",
            1,
            5,
            175.80,
            0.0,
            "=G{r}*1",
            "=IF(K{r}<=2,1,1)",
            "=IF(K{r}<=2,140.00,175.80)",
            "=G{r}*2",
            "=IF(N{r}<=2,1,1)",
            "=IF(N{r}<=2,140.00,175.80)",
            "=G{r}*4",
            1,
            "=IF(Q{r}<=2,140.00,175.80)",
            "BULK: 5-pack = C$35.16/ea",
            "Min batch 2 pcs (~C$140.00); 5-pack (~C$175.80) covers all 4 sticks + 1 spare.",
        ),
        (
            "PCB-02",
            "PCBA (JLCPCB)",
            "grip_control_pcb (36x26mm Economic Top-Side, PCF8574T + 8x JST-GH + HAPTIC pads)",
            "pcb/grip_control_pcb/jlcpcb/ (JLCPCB Economic SMT)",
            "JLCPCB Economic",
            "pcb/grip_control_pcb/jlcpcb/",
            1,
            5,
            77.75,
            0.0,
            "=G{r}*1",
            1,
            "=IF(K{r}<=2,57.00,77.75)",
            "=G{r}*2",
            1,
            "=IF(N{r}<=2,57.00,77.75)",
            "=G{r}*4",
            1,
            "=IF(Q{r}<=2,57.00,77.75)",
            "BULK: 5-pack = C$15.55/ea",
            "2-pc batch ~C$57.00; 5-pack C$77.75 covers all 4 grips + 1 spare.",
        ),
        (
            "PCB-03",
            "PCBA (JLCPCB)",
            "mt6701_sensor_pod (18x18mm Economic Top-Side MINUS U1; U1 chips in AE-03 above)",
            "pcb/mt6701_sensor_pod/jlcpcb/ (JLCPCB Economic SMT)",
            "JLCPCB Economic",
            "pcb/mt6701_sensor_pod/jlcpcb/",
            4,
            20,
            42.00,
            0.0,
            "=G{r}*1",
            1,
            "=IF(K{r}<=5,29.82,IF(K{r}<=10,30.00,42.00))",
            "=G{r}*2",
            1,
            "=IF(N{r}<=5,29.82,IF(N{r}<=10,30.00,42.00))",
            "=G{r}*4",
            1,
            "=IF(Q{r}<=5,29.82,IF(Q{r}<=10,30.00,42.00))",
            "BULK: 20-pack = C$42.00",
            "5-pack minus U1 = C$29.82; 10-pack ~C$30.00; 20-pack ~C$42.00 (covers 16 pods + 4 spares). MT6701CT ICs counted in AE-03.",
        ),
    ]
    for p in pcb_rows:
        vals = [
            p[0],
            p[1],
            p[2],
            p[3],
            p[4],
            p[5],
            p[6],
            p[7],
            p[8],
            p[9],
            p[10].format(r=r),
            p[11].format(r=r) if isinstance(p[11], str) else p[11],
            p[12].format(r=r),
            p[13].format(r=r),
            p[14].format(r=r) if isinstance(p[14], str) else p[14],
            p[15].format(r=r),
            p[16].format(r=r),
            p[17],
            p[18].format(r=r),
            p[19],
            p[20],
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = AMBER_FILL
            c.border = CELL_BORDER
            if col_idx == 4:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx == 20:
                c.font = TAG_AMBER_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 5):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (7, 8, 11, 12, 14, 15, 17, 18):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (9, 10, 13, 16, 19):
                c.font = BOLD_FONT if col_idx in (13, 16, 19) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        write_editable_tracking_cells(ws, r, track_start_col)
        ws.row_dimensions[r].height = 28
        r += 1
    pcb_end = r - 1
    refs["pcb_range"] = (pcb_start, pcb_end)
    ws.cell(row=r, column=3, value="Subtotal — JLCPCB Stick PCBAs").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = GREEN_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    for col_idx in (13, 16, 19, track_start_col + 3):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{pcb_start}:{col_let}{pcb_end})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[r].height = 22
    refs["pcb_sub"] = r
    r += 1

    # Section 4: 3D Printing Options (Choose 1 of 3)
    style_section_bar(ws, r, max_col, "SECTION 4 — 3D PRINTING TIERS (Choose 1 Option Below — NOT Summed Together)")
    r += 1
    prt_start = r
    print_rows = [
        (
            "PRT-OPT1",
            "3D Print (Home FDM)",
            "Option 1: Zero-SLS Home Print (PA-CF / PETG-CF Core + ASA/PETG Grips, Housings & 0.12mm Caps)",
            "cad/ORDER_AND_PRINT/ (Home PA-CF/PETG-CF + ASA)",
            "Home Printer",
            "cad/ORDER_AND_PRINT/",
            1,
            1,
            20.00,
            0.0,
            1,
            1,
            25.00,
            2,
            1,
            "=2*20.00",
            4,
            1,
            "=4*17.00",
            "BEST VALUE (~C$17-20/stick)",
            "Print Folder 1 cams/yokes flat @ 100% infill / 5 walls in PA-CF/PETG-CF + Folder 3 grips/housings in ASA/PETG.",
            "print_home",
        ),
        (
            "PRT-OPT2",
            "3D Print (Smart SLS)",
            "Option 2: JLCPCB Smart Minimal SLS (4 critical small parts: stubs, couplers, cams, rollers) + Home FDM",
            "cad/ORDER_AND_PRINT/1_JLCPCB_SLS (4 small parts)",
            "JLCPCB SLS + Home",
            "cad/ORDER_AND_PRINT/1_JLCPCB_SLS...",
            1,
            1,
            34.00,
            0.0,
            1,
            1,
            "=22.00+18.00",
            2,
            1,
            "=36.00+32.00",
            4,
            1,
            "=68.00+64.00",
            "HYBRID PRECISION",
            "Outsources only the 4 small tight-tolerance Folder 1 parts (~C$22/1S, ~C$36/2S, ~C$68/4S SLS) + Home FDM yokes/grips/housings.",
            "print_smart",
        ),
        (
            "PRT-OPT3",
            "3D Print (Full SLS+SLA)",
            "Option 3: Full JLCPCB 3201PA-F SLS Core + SLA Thumb Caps + Home ASA/PETG Grips & Housings",
            "cad/ORDER_AND_PRINT/ (JLCPCB 3201PA-F SLS + SLA)",
            "JLCPCB SLS+SLA + Home",
            "cad/ORDER_AND_PRINT/",
            1,
            1,
            62.00,
            0.0,
            1,
            1,
            "=92.00+14.00+9.00",
            2,
            1,
            "=92.00+14.00+18.00",
            4,
            1,
            "=184.00+28.00+36.00",
            "TURNKEY CORE",
            "Full Folder 1 SLS (C$92/2S, C$184/4S) + Stick SLA caps (C$14/2S, C$28/4S) + Home FDM grips/housings (C$9/stick).",
            "print_full",
        ),
    ]
    for idx, pr in enumerate(print_rows):
        fill = ZEBRA_FILL if idx % 2 == 1 else WHITE_FILL
        vals = list(pr[:21])
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = fill
            c.border = CELL_BORDER
            if col_idx == 4:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx == 20:
                c.font = TAG_AMBER_FONT if idx == 0 else TAG_MUTED_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 5):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (7, 8, 11, 12, 14, 15, 17, 18):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (9, 10, 13, 16, 19):
                c.font = BOLD_FONT if col_idx in (13, 16, 19) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        write_editable_tracking_cells(ws, r, track_start_col)
        ws.row_dimensions[r].height = 28
        refs[pr[21]] = r
        r += 1
    prt_end = r - 1
    refs["prt_range"] = (prt_start, prt_end)

    # Section 5A: Stick-Only Local / Hardware-Store SKUs (Peach/Red highlight)
    style_section_bar(
        ws,
        r,
        max_col,
        "SECTION 5A — STICK-ONLY LOCAL / HARDWARE-STORE SKUs (Needs Manual Pick — Strictly 1 SKU per Row)",
        RED_FILL,
    )
    r += 1
    stick_screws_start = r
    stick_local_screws = [
        (
            "LOC-S01",
            "Fasteners (Local)",
            "M3 x 20 mm Socket Head Cap Screw (SHCS), Stainless",
            "M3x20mm socket head cap screw stainless",
            "Local / Hardware Store",
            "Needs Manual Pick",
            1,
            10,
            2.50,
            0.0,
            "NEEDS MANUAL PICK",
            "Where used: index_trigger pivot axle (1/S).",
        ),
        (
            "LOC-S02",
            "Fasteners (Local)",
            "M4 x 10 mm Nylon-Tipped Set Screw (Grub Screw)",
            "M4x10mm nylon tip set screw grub screw",
            "Local / Hardware Store",
            "Needs Manual Pick",
            1,
            5,
            4.50,
            0.0,
            "NEEDS MANUAL PICK",
            "Where used: optional gimbal dry-clutch tension damper (1/S).",
        ),
        (
            "LOC-S03",
            "Fasteners (Local)",
            "M5 x 20 mm Socket Head Cap Screw (SHCS), Stainless",
            "M5x20mm socket head cap screw stainless",
            "Local / Hardware Store",
            "Needs Manual Pick",
            4,
            10,
            4.50,
            0.0,
            "NEEDS MANUAL PICK",
            "Where used: 2x cam_arm pivots + 2x 625-2RS follower axles (4/S).",
        ),
    ]
    for mr in stick_local_screws:
        vals = [
            mr[0],
            mr[1],
            mr[2],
            mr[3],
            mr[4],
            mr[5],
            mr[6],
            mr[7],
            mr[8],
            mr[9],
            f"=G{r}*1",
            f"=CEILING(K{r}/H{r},1)",
            f"=IF(L{r}>0,L{r}*I{r}+J{r},0)",
            f"=G{r}*2",
            f"=CEILING(N{r}/H{r},1)",
            f"=IF(O{r}>0,O{r}*I{r}+J{r},0)",
            f"=G{r}*4",
            f"=CEILING(Q{r}/H{r},1)",
            f"=IF(R{r}>0,R{r}*I{r}+J{r},0)",
            mr[10],
            mr[11],
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = RED_FILL
            c.border = CELL_BORDER
            if col_idx == 4:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx == 20:
                c.font = TAG_RED_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 5, 6):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (7, 8, 11, 12, 14, 15, 17, 18):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (9, 10, 13, 16, 19):
                c.font = BOLD_FONT if col_idx in (13, 16, 19) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        write_editable_tracking_cells(ws, r, track_start_col)
        ws.row_dimensions[r].height = 28
        r += 1
    stick_screws_end = r - 1
    refs["stick_screws_range"] = (stick_screws_start, stick_screws_end)

    ws.cell(row=r, column=3, value="Subtotal — Stick-Only Local Screws (LOC-S01..S03, Included in Both Sticks-Only & Combined Rigs)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = RED_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    for col_idx in (13, 16, 19, track_start_col + 3):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{stick_screws_start}:{col_let}{stick_screws_end})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[r].height = 22
    refs["stick_loc_screws_sub"] = r
    r += 1

    # LOC-S04: Sticks-Only Wired USB-C Cable (Excluded when building Dashboard)
    usbc_vals = [
        "LOC-S04",
        "USB-C (Sticks-Only)",
        "USB-C to USB-C Data/Power Cable (1.5-2 m, 3A)",
        "USB-C to USB-C data cable 2m 60W",
        "Local / Amazon / AE",
        "Needs Manual Pick",
        1,
        1,
        8.00,
        0.0,
        f"=G{r}*1",
        f"=CEILING(K{r}/H{r},1)",
        f"=L{r}*I{r}+J{r}",
        f"=G{r}*2",
        f"=CEILING(N{r}/H{r},1)",
        f"=O{r}*I{r}+J{r}",
        f"=G{r}*4",
        f"=CEILING(Q{r}/H{r},1)",
        f"=R{r}*I{r}+J{r}",
        "STICKS-ONLY WIRED (Skip w/ Dash)",
        "Where used: Sticks-Only wired host link. EXCLUDED when building Dashboard (Dashboard includes L-CHG/R-CHG bulkheads + hub).",
    ]
    for col_idx, v in enumerate(usbc_vals, start=1):
        c = ws.cell(row=r, column=col_idx, value=v)
        c.fill = RED_FILL
        c.border = CELL_BORDER
        if col_idx == 4:
            c.font = SEARCH_FONT
            c.alignment = ALIGN_LEFT
        elif col_idx == 20:
            c.font = TAG_RED_FONT
            c.alignment = ALIGN_CENTER
        elif col_idx in (1, 5, 6):
            c.font = BODY_FONT
            c.alignment = ALIGN_CENTER
        elif col_idx in (7, 8, 11, 12, 14, 15, 17, 18):
            c.font = BODY_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = INT_FMT
        elif col_idx in (9, 10, 13, 16, 19):
            c.font = BOLD_FONT if col_idx in (13, 16, 19) else BODY_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
        else:
            c.font = BODY_FONT
            c.alignment = ALIGN_LEFT
    write_editable_tracking_cells(ws, r, track_start_col)
    ws.row_dimensions[r].height = 28
    refs["manual_usbc"] = r
    r += 1

    # Section 5B: Shared Local Screws (Mirrored from Tab 4 Section B, Amber highlight)
    style_section_bar(
        ws,
        r,
        max_col,
        "SECTION 5B — SHARED LOCAL SCREWS (Tracked on Tab 4 'Shared Bulk & Cart Ref' Sec B — Mirrored Here, Deduplicated in Rig Summary)",
        AMBER_FILL,
    )
    r += 1
    sh_loc_start = r
    for item in SHARED_LOCAL_ITEMS:
        src = shared_local_rows[item.ref]
        vals = [
            f"='Shared Bulk & Cart Ref'!A{src}",
            f"='Shared Bulk & Cart Ref'!C{src}",
            f"='Shared Bulk & Cart Ref'!D{src}",
            f"='Shared Bulk & Cart Ref'!E{src}",
            f"='Shared Bulk & Cart Ref'!F{src}",
            f"='Shared Bulk & Cart Ref'!G{src}",
            f"='Shared Bulk & Cart Ref'!H{src}",
            f"='Shared Bulk & Cart Ref'!J{src}",
            f"='Shared Bulk & Cart Ref'!K{src}",
            f"='Shared Bulk & Cart Ref'!L{src}",
            f"=G{r}*1",
            f"=CEILING(K{r}/H{r},1)",
            f"=IF(L{r}>0,L{r}*I{r}+J{r},0)",
            f"=G{r}*2",
            f"=CEILING(N{r}/H{r},1)",
            f"=IF(O{r}>0,O{r}*I{r}+J{r},0)",
            f"=G{r}*4",
            f"=CEILING(Q{r}/H{r},1)",
            f"=IF(R{r}>0,R{r}*I{r}+J{r},0)",
            f"='Shared Bulk & Cart Ref'!X{src}",
            f"='Shared Bulk & Cart Ref'!Y{src}",
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = AMBER_FILL
            c.border = CELL_BORDER
            if col_idx == 4:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx == 20:
                c.font = TAG_AMBER_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 5, 6):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (7, 8, 11, 12, 14, 15, 17, 18):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (9, 10, 13, 16, 19):
                c.font = BOLD_FONT if col_idx in (13, 16, 19) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        write_mirrored_tracking_cells(ws, r, track_start_col, "'Shared Bulk & Cart Ref'", src, tab4_track_col)
        ws.row_dimensions[r].height = 28
        r += 1
    sh_loc_end = r - 1

    ws.cell(row=r, column=3, value="Subtotal — Shared Local Screws (Standalone Sticks View)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = GREEN_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    for col_idx in (13, 16, 19, track_start_col + 3):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{sh_loc_start}:{col_let}{sh_loc_end})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[r].height = 22
    refs["stick_shared_loc_sub"] = r
    r += 1

    # Section 6: Optional Wireless 21700 Batteries (Split 1 SKU per row)
    style_section_bar(ws, r, max_col, "SECTION 6 — OPTIONAL WIRELESS STICK BATTERY UPGRADE (Skip for Wired Day-1 — 1 SKU per Row)")
    r += 1
    bat_start = r
    bat_rows = [
        (
            "OPT-B01",
            "Battery (Optional)",
            "Protected 21700 Li-Ion Battery Cell (3.7V 5000mAh w/ PCM, <=75.0x21.7mm)",
            "protected 21700 5000mAh Li-Ion battery PCM",
            "Battery Specialist",
            "Local / 18650Canada",
            1,
            1,
            13.00,
            0.0,
            "Skip for Day-1 wired operation; add anytime via rear stick ports. MUST have built-in protection PCB.",
        ),
        (
            "OPT-B02",
            "Battery (Optional)",
            "JST-PH 2.0 mm 2-Pin Pre-Crimped Wire Lead (150 mm)",
            "JST PH 2.0mm 2 pin male cable 150mm 22AWG",
            "Local / AE",
            "Verify Red=Pin1(+)",
            1,
            5,
            3.50,
            0.0,
            "Where used: 1 lead per stick battery holster; 5-pack covers 1, 2, AND 4 sticks. Verify Red=Pin1(+) Black=Pin2(-).",
        ),
        (
            "OPT-B03",
            "Battery (Optional)",
            "21700 / AA Battery Spring Contact Plate Pair (+/-)",
            "battery spring contact plate positive negative pair",
            "Local / AE",
            "Needs Manual Pick",
            1,
            10,
            3.00,
            0.0,
            "Where used: 1 +/- spring contact pair per stick battery holster; 10-pack covers 1, 2, AND 4 sticks.",
        ),
    ]
    for idx, br in enumerate(bat_rows):
        fill = ZEBRA_FILL if idx % 2 == 1 else WHITE_FILL
        vals = [
            br[0],
            br[1],
            br[2],
            br[3],
            br[4],
            br[5],
            br[6],
            br[7],
            br[8],
            br[9],
            f"=G{r}*1",
            f"=CEILING(K{r}/H{r},1)",
            f"=L{r}*I{r}+J{r}",
            f"=G{r}*2",
            f"=CEILING(N{r}/H{r},1)",
            f"=O{r}*I{r}+J{r}",
            f"=G{r}*4",
            f"=CEILING(Q{r}/H{r},1)",
            f"=R{r}*I{r}+J{r}",
            "OPTIONAL WIRELESS",
            br[10],
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = fill
            c.border = CELL_BORDER
            if col_idx == 4:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx == 20:
                c.font = TAG_MUTED_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 5, 6):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (7, 8, 11, 12, 14, 15, 17, 18):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (9, 10, 13, 16, 19):
                c.font = BOLD_FONT if col_idx in (13, 16, 19) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        write_editable_tracking_cells(ws, r, track_start_col)
        ws.row_dimensions[r].height = 26
        r += 1
    bat_end = r - 1
    refs["bat_range"] = (bat_start, bat_end)
    ws.cell(row=r, column=3, value="Subtotal — Optional Wireless Battery Kit (21700 + JST-PH + Contacts)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = SECTION_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    for col_idx in (13, 16, 19, track_start_col + 3):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{bat_start}:{col_let}{bat_end})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[r].height = 22
    refs["bat_sub"] = r
    r += 2

    # Scenario Totals on Sheet 2
    style_section_bar(ws, r, max_col, "JOYSTICKS STANDALONE SCENARIO TOTALS (AliExpress + PCBAs + Print + Stick Local + Shared Local Screws + Direct USB-C)")
    r += 1
    scen_defs = [
        ("Sticks-Only Wired — Zero-SLS Home Print", "print_home", False, "tot_wired_home"),
        ("Sticks-Only Full Wireless — Zero-SLS Home Print (+21700)", "print_home", True, "tot_wire_home"),
        ("Sticks-Only Wired — Smart Minimal SLS + Home FDM", "print_smart", False, "tot_wired_smart"),
        ("Sticks-Only Full Wireless — Smart Minimal SLS (+21700)", "print_smart", True, "tot_wire_smart"),
        ("Sticks-Only Wired — Full JLCPCB SLS+SLA + Home FDM", "print_full", False, "tot_wired_full"),
        ("Sticks-Only Full Wireless — Full JLCPCB SLS+SLA (+21700)", "print_full", True, "tot_wire_full"),
    ]
    for label, pr_key, has_bat, out_key in scen_defs:
        ws.cell(row=r, column=3, value=label).font = BOLD_FONT
        for col_idx in range(1, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = GREEN_FILL
            ws.cell(row=r, column=col_idx).border = CELL_BORDER
        for col_idx in (13, 16, 19):
            col_let = get_column_letter(col_idx)
            parts = [
                f"{col_let}{refs['ae_stick_sub']}",
                f"{col_let}{refs['ae_shared_sub']}",
                f"{col_let}{refs['pcb_sub']}",
                f"{col_let}{refs[pr_key]}",
                f"{col_let}{refs['stick_loc_screws_sub']}",
                f"{col_let}{refs['manual_usbc']}",
                f"{col_let}{refs['stick_shared_loc_sub']}",
            ]
            if has_bat:
                parts.append(f"{col_let}{refs['bat_sub']}")
            c = ws.cell(row=r, column=col_idx, value="=" + "+".join(parts))
            c.font = BOLD_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
        ws.row_dimensions[r].height = 22
        refs[out_key] = r
        r += 1

    r += 1
    # Tab 2 Actual Spend Totals (in Actual Cost column Y)
    cost_col = track_start_col + 3  # Y
    cost_let = get_column_letter(cost_col)
    style_section_bar(ws, r, max_col, "JOYSTICKS TAB — LIVE ACTUAL SPEND TOTALS (CAD)")
    r += 1
    ws.cell(row=r, column=3, value="Actual Spent — Stick-Only Lines (Excl. Shared AE & Shared Local)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = ZEBRA_FILL
        ws.cell(row=r, column=col_idx).border = CELL_BORDER
    c_so = ws.cell(
        row=r,
        column=cost_col,
        value=(
            f"={cost_let}{refs['ae_stick_sub']}+{cost_let}{refs['pcb_sub']}"
            f"+SUM({cost_let}{prt_start}:{cost_let}{prt_end})+{cost_let}{refs['stick_loc_screws_sub']}"
            f"+{cost_let}{refs['manual_usbc']}+{cost_let}{refs['bat_sub']}"
        ),
    )
    c_so.font = BOLD_FONT
    c_so.alignment = ALIGN_RIGHT
    c_so.number_format = CAD_FMT
    ws.row_dimensions[r].height = 22
    refs["stick_only_act"] = r
    r += 1

    ws.cell(row=r, column=3, value="TOTAL ACTUAL SPENT — ALL JOYSTICKS TAB LINES (Incl. Shared)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = GREEN_FILL
        ws.cell(row=r, column=col_idx).border = TOP_THIN_BOTTOM_DOUBLE
    c_all = ws.cell(
        row=r,
        column=cost_col,
        value=f"={cost_let}{refs['stick_only_act']}+{cost_let}{refs['ae_shared_sub']}+{cost_let}{refs['stick_shared_loc_sub']}",
    )
    c_all.font = BOLD_FONT
    c_all.alignment = ALIGN_RIGHT
    c_all.number_format = CAD_FMT
    ws.row_dimensions[r].height = 24
    refs["stick_all_act"] = r

    widths = apply_tracking_col_widths(
        {
            1: 11,
            2: 22,
            3: 48,
            4: 44,
            5: 19,
            6: 22,
            7: 10,
            8: 10,
            9: 13,
            10: 11,
            11: 8,
            12: 9,
            13: 12,
            14: 8,
            15: 9,
            16: 12,
            17: 8,
            18: 9,
            19: 12,
            20: 26,
            21: 54,
        },
        track_start_col,
    )
    set_col_widths(ws, widths)
    return refs


def build_dashboard_bom(wb: Workbook, cart_info: dict) -> dict:
    """Build Tab 3: 'Dashboard BOM (1-2 Units)' and return key row indices."""
    ws = wb.create_sheet("Dashboard BOM (1-2 Units)")
    ws.views.sheetView[0].showGridLines = True
    track_start_col = 19  # S..W
    max_col = 23  # A..W
    style_banner(
        ws,
        max_col,
        "HEAVYSIM COCKPIT — DASHBOARD BOM (1 OR 2 UNITS)",
        "1-SKU-per-row procurement spec w/ live Purchase Tracking (Cols S-W). Shared items link from 'Shared Bulk & Cart Ref'.",
    )

    headers = [
        "Ref #",
        "Category",
        "Item & Commercial Specification",
        "Search Term",
        "Source / Tier",
        "Link / Reference",
        "Qty / Dash",
        "Pack Size",
        "Pack Price",
        "Extra Ship",
        "1D Qty",
        "1D Packs",
        "1D Cost",
        "2D Qty",
        "2D Packs",
        "2D Cost",
        "Tag / Status",
        "Notes / Where Used & Sourcing Guidance",
        *TRACKING_HEADERS,
    ]
    hdr_row = 4
    for col_idx, h in enumerate(headers, start=1):
        c = ws.cell(row=hdr_row, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = TRACK_HEADER_FILL if col_idx >= track_start_col else NAVY_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.row_dimensions[hdr_row].height = 28
    ws.freeze_panes = "A5"  # Freeze rows 1..4 only (Google Sheets safe)

    cart_row_map: dict[int, int] = cart_info["cart_rows"]
    shared_local_rows: dict[str, int] = cart_info["shared_local_rows"]
    tab4_track_col: int = cart_info["track_start_col"]
    refs: dict = {"track_start_col": track_start_col, "ae_rows": {}}
    r = 5

    def write_ali_rows(
        items: list[AliExpressItem],
        section_label: str,
        sub_key: str,
        sub_label: str,
        is_shared: bool,
    ) -> tuple[int, int]:
        nonlocal r
        style_section_bar(ws, r, max_col, section_label)
        r += 1
        sec_start = r
        for idx, item in enumerate(items):
            src = cart_row_map[item.cart_no]
            refs["ae_rows"][item.cart_no] = r
            fill = row_fill_for_highlight(item.highlight, idx)
            vals = [
                f"AE-{item.cart_no:02d}",
                item.category,
                f"='Shared Bulk & Cart Ref'!D{src}",
                f"='Shared Bulk & Cart Ref'!E{src}",
                f"='Shared Bulk & Cart Ref'!F{src}",
                f'=HYPERLINK("{item.url}", "Open AliExpress")',
                f"='Shared Bulk & Cart Ref'!I{src}",
                f"='Shared Bulk & Cart Ref'!J{src}",
                f"='Shared Bulk & Cart Ref'!K{src}",
                f"='Shared Bulk & Cart Ref'!L{src}",
                f"=G{r}*1",
                f"=CEILING(K{r}/H{r},1)",
                f"=IF(L{r}>0,L{r}*I{r}+J{r},0)",
                f"=G{r}*2",
                f"=CEILING(N{r}/H{r},1)",
                f"=IF(O{r}>0,O{r}*I{r}+J{r},0)",
                item.tag,
                item.notes,
            ]
            for col_idx, v in enumerate(vals, start=1):
                c = ws.cell(row=r, column=col_idx, value=v)
                c.fill = fill
                c.border = CELL_BORDER
                if col_idx == 6:
                    c.font = LINK_FONT
                    c.alignment = ALIGN_CENTER
                elif col_idx == 4:
                    c.font = SEARCH_FONT
                    c.alignment = ALIGN_LEFT
                elif col_idx == 17:
                    c.font = tag_font_for_highlight(item.highlight)
                    c.alignment = ALIGN_CENTER
                elif col_idx in (1, 5):
                    c.font = BODY_FONT
                    c.alignment = ALIGN_CENTER
                elif col_idx in (7, 8, 11, 12, 14, 15):
                    c.font = BODY_FONT
                    c.alignment = ALIGN_RIGHT
                    c.number_format = INT_FMT
                elif col_idx in (9, 10, 13, 16):
                    c.font = BOLD_FONT if col_idx in (13, 16) else BODY_FONT
                    c.alignment = ALIGN_RIGHT
                    c.number_format = CAD_FMT
                else:
                    c.font = BODY_FONT
                    c.alignment = ALIGN_LEFT
            if is_shared:
                write_mirrored_tracking_cells(ws, r, track_start_col, "'Shared Bulk & Cart Ref'", src, tab4_track_col)
            else:
                write_editable_tracking_cells(ws, r, track_start_col)
            ws.row_dimensions[r].height = 28
            r += 1
        sec_end = r - 1
        ws.cell(row=r, column=3, value=sub_label).font = BOLD_FONT
        for col_idx in range(1, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = GREEN_FILL
            ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
        for col_idx in (13, 16, track_start_col + 3):
            col_let = get_column_letter(col_idx)
            c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{sec_start}:{col_let}{sec_end})")
            c.font = BOLD_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
        ws.row_dimensions[r].height = 22
        refs[sub_key] = r
        r += 1
        return sec_start, sec_end

    dash_ali = [it for it in ALIEXPRESS_ITEMS if it.scope == "Dashboard"]
    shared_ali = [it for it in ALIEXPRESS_ITEMS if it.scope == "Shared"]

    d1_start, d1_end = write_ali_rows(
        dash_ali,
        "SECTION 1 — ALIEXPRESS DASHBOARD-SPECIFIC PARTS (16 Verified Cart Lines)",
        "ae_dash_sub",
        "Subtotal — AliExpress Dashboard-Specific Parts",
        is_shared=False,
    )
    refs["d1_range"] = (d1_start, d1_end)

    write_ali_rows(
        shared_ali,
        "SECTION 2 — ALIEXPRESS SHARED PARTS (Tracked on Tab 4 — Mirrored Here, Deduplicated in Rig Summary)",
        "ae_shared_sub",
        "Subtotal — AliExpress Shared Parts (Standalone Dashboard View)",
        is_shared=True,
    )

    # Section 3: 3D Printing Options (Dashboard)
    style_section_bar(ws, r, max_col, "SECTION 3 — DASHBOARD 3D PRINTING TIERS (Choose 1 Option Below)")
    r += 1
    dprt_start = r
    dprint_rows = [
        (
            "DPRT-OPT1",
            "3D Print (Home FDM)",
            "Option 1: Home ASA / Matte PETG Enclosure, Lid, Faceplates, DevKit Cradle + 0.12mm Knobs",
            "cad/ORDER_AND_PRINT/3_PRINT_AT_HOME (ASA/PETG)",
            "Home Printer",
            "cad/ORDER_AND_PRINT/3_PRINT_AT_HOME...",
            1,
            1,
            20.00,
            0.0,
            1,
            1,
            20.00,
            2,
            2,
            38.00,
            "BEST VALUE",
            "Fits 350mm bed flat (console_housing 324x140mm); saves ~C$20/dash vs JLCPCB SLA knobs.",
            "dprint_home",
        ),
        (
            "DPRT-OPT2",
            "3D Print (SLA+Home)",
            "Option 2: JLCPCB SLA Resin Console Knobs (Lever/CAT/Ign) + Home ASA/PETG Enclosure",
            "cad/ORDER_AND_PRINT/2_JLCPCB_SLA (Imagine Black)",
            "JLCPCB SLA + Home",
            "cad/ORDER_AND_PRINT/2_JLCPCB_SLA...",
            1,
            1,
            40.46,
            0.0,
            1,
            1,
            "=20.46+20.00",
            2,
            2,
            "=40.92+38.00",
            "TURNKEY KNOBS",
            "Imagine Black SLA knobs (~C$20.46/dash) + Home ASA/PETG housing/lid/faceplates (~C$20/1D, ~C$38/2D).",
            "dprint_sla",
        ),
    ]
    for idx, dr in enumerate(dprint_rows):
        fill = ZEBRA_FILL if idx % 2 == 1 else WHITE_FILL
        vals = list(dr[:18])
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = fill
            c.border = CELL_BORDER
            if col_idx == 4:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx == 17:
                c.font = TAG_AMBER_FONT if idx == 0 else TAG_MUTED_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 5):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (7, 8, 11, 12, 14, 15):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (9, 10, 13, 16):
                c.font = BOLD_FONT if col_idx in (13, 16) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        write_editable_tracking_cells(ws, r, track_start_col)
        ws.row_dimensions[r].height = 28
        refs[dr[18]] = r
        r += 1
    dprt_end = r - 1
    refs["dprt_range"] = (dprt_start, dprt_end)

    # Section 4A: Dashboard-Only Local / Manual Pick (Peach/Red highlight, 1 SKU per row)
    style_section_bar(
        ws,
        r,
        max_col,
        "SECTION 4A — DASHBOARD-ONLY LOCAL / MANUAL-PICK SKUs (Needs Manual Pick — Strictly 1 SKU per Row)",
        RED_FILL,
    )
    r += 1
    dman_start = r
    dman_rows = [
        (
            "LOC-D01",
            "Hinges (Manual Pick)",
            "40 x 36 mm Constant-Torque M5 Friction Hinge",
            "constant torque friction hinge 40x36mm M5",
            "Amazon / McMaster / Specialty",
            "Needs Manual Pick",
            2,
            1,
            8.30,
            0.0,
            "Where used: mounts 2-piece clamshell lid at X=+/-68mm into recessed housing seats w/ 144-deg rear stops.",
        ),
        (
            "LOC-D02",
            "Switches (Manual Pick)",
            "12 mm Flat-Paddle Toggle Switch, SPST ON-OFF (Latching, <=15 mm paddle)",
            "12mm flat paddle toggle switch ON-OFF latching 15mm",
            "DigiKey / Mouser / Local",
            "Needs Manual Pick",
            1,
            1,
            3.80,
            0.0,
            "Where used: Center Tray LIGHTS switch (12.2mm cutout). CRITICAL: <=15mm flat paddle for >=7.0mm closed-lid glass clearance.",
        ),
        (
            "LOC-D03",
            "Switches (Manual Pick)",
            "12 mm Flat-Paddle Toggle Switch, SPDT (ON)-OFF-(ON) (Momentary, <=15 mm paddle)",
            "12mm flat paddle momentary toggle switch ON-OFF-ON",
            "DigiKey / Mouser / Local",
            "Needs Manual Pick",
            1,
            1,
            4.15,
            0.0,
            "Where used: Center Tray 3-WAY AUX switch (12.2mm cutout -> PCF8574 P4 & P5). CRITICAL: <=15mm flat paddle.",
        ),
        (
            "LOC-D04",
            "LED Resistor",
            "220 Ohm 1/4W Axial Film Resistor",
            "220 ohm 1/4W resistor",
            "Local / Electronics Shop",
            "Needs Manual Pick",
            1,
            10,
            1.00,
            0.0,
            "Where used: current-limiting resistor in series with 19mm Green Start button 5V LED (10-pack covers 1 & 2 dashboards).",
        ),
        (
            "LOC-D05",
            "Fasteners (Local)",
            "M5 x 12 mm Socket Head Cap Screw (SHCS), Stainless",
            "M5x12mm socket head cap screw stainless",
            "Local / Hardware Store",
            "Needs Manual Pick",
            4,
            10,
            3.50,
            0.0,
            "Where used: lower friction hinge leaves into M5 brass inserts (4/D).",
        ),
        (
            "LOC-D06",
            "Fasteners (Local)",
            "M5 x 16 mm Socket Head Cap Screw (SHCS), Stainless",
            "M5x16mm socket head cap screw stainless",
            "Local / Hardware Store",
            "Needs Manual Pick",
            4,
            10,
            3.50,
            0.0,
            "Where used: upper friction hinge leaves through lid knuckles w/ M5 nylocs (4/D).",
        ),
        (
            "LOC-D07",
            "Fasteners (Local)",
            "M6 x 35 mm Knurled Thumb Screw",
            "M6x35mm knurled thumb screw",
            "Local / Hardware Store",
            "Needs Manual Pick",
            1,
            2,
            3.50,
            0.0,
            "Where used: under-desk anti-slide clamp (1/D).",
        ),
    ]
    for dm in dman_rows:
        vals = [
            dm[0],
            dm[1],
            dm[2],
            dm[3],
            dm[4],
            dm[5],
            dm[6],
            dm[7],
            dm[8],
            dm[9],
            f"=G{r}*1",
            f"=CEILING(K{r}/H{r},1)",
            f"=L{r}*I{r}+J{r}",
            f"=G{r}*2",
            f"=CEILING(N{r}/H{r},1)",
            f"=O{r}*I{r}+J{r}",
            "NEEDS MANUAL PICK",
            dm[10],
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = RED_FILL
            c.border = CELL_BORDER
            if col_idx == 4:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx == 17:
                c.font = TAG_RED_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 5, 6):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (7, 8, 11, 12, 14, 15):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (9, 10, 13, 16):
                c.font = BOLD_FONT if col_idx in (13, 16) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        write_editable_tracking_cells(ws, r, track_start_col)
        ws.row_dimensions[r].height = 28
        r += 1
    dman_end = r - 1
    refs["dman_range"] = (dman_start, dman_end)
    ws.cell(row=r, column=3, value="Subtotal — Dashboard-Only Local / Manual-Pick Hardware (LOC-D01..D07)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = RED_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    for col_idx in (13, 16, track_start_col + 3):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{dman_start}:{col_let}{dman_end})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[r].height = 22
    refs["dman_sub"] = r
    r += 1

    # Section 4B: Shared Local Screws (Mirrored from Tab 4 Section B, Amber highlight)
    style_section_bar(
        ws,
        r,
        max_col,
        "SECTION 4B — SHARED LOCAL SCREWS (Tracked on Tab 4 'Shared Bulk & Cart Ref' Sec B — Mirrored Here, Deduplicated in Rig Summary)",
        AMBER_FILL,
    )
    r += 1
    dsh_start = r
    for item in SHARED_LOCAL_ITEMS:
        src = shared_local_rows[item.ref]
        vals = [
            f"='Shared Bulk & Cart Ref'!A{src}",
            f"='Shared Bulk & Cart Ref'!C{src}",
            f"='Shared Bulk & Cart Ref'!D{src}",
            f"='Shared Bulk & Cart Ref'!E{src}",
            f"='Shared Bulk & Cart Ref'!F{src}",
            f"='Shared Bulk & Cart Ref'!G{src}",
            f"='Shared Bulk & Cart Ref'!I{src}",
            f"='Shared Bulk & Cart Ref'!J{src}",
            f"='Shared Bulk & Cart Ref'!K{src}",
            f"='Shared Bulk & Cart Ref'!L{src}",
            f"=G{r}*1",
            f"=CEILING(K{r}/H{r},1)",
            f"=IF(L{r}>0,L{r}*I{r}+J{r},0)",
            f"=G{r}*2",
            f"=CEILING(N{r}/H{r},1)",
            f"=IF(O{r}>0,O{r}*I{r}+J{r},0)",
            f"='Shared Bulk & Cart Ref'!X{src}",
            f"='Shared Bulk & Cart Ref'!Y{src}",
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = AMBER_FILL
            c.border = CELL_BORDER
            if col_idx == 4:
                c.font = SEARCH_FONT
                c.alignment = ALIGN_LEFT
            elif col_idx == 17:
                c.font = TAG_AMBER_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 5, 6):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (7, 8, 11, 12, 14, 15):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (9, 10, 13, 16):
                c.font = BOLD_FONT if col_idx in (13, 16) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        write_mirrored_tracking_cells(ws, r, track_start_col, "'Shared Bulk & Cart Ref'", src, tab4_track_col)
        ws.row_dimensions[r].height = 28
        r += 1
    dsh_end = r - 1
    ws.cell(row=r, column=3, value="Subtotal — Shared Local Screws (Standalone Dashboard View)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = GREEN_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    for col_idx in (13, 16, track_start_col + 3):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{dsh_start}:{col_let}{dsh_end})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[r].height = 22
    refs["dash_shared_loc_sub"] = r
    r += 2

    # Scenario totals on Sheet 3
    style_section_bar(ws, r, max_col, "DASHBOARD STANDALONE SCENARIO TOTALS")
    r += 1
    for label, pr_key, out_key in (
        ("Dashboard Total — Home FDM Print (ASA/PETG + 0.12mm Knobs)", "dprint_home", "dtot_home"),
        ("Dashboard Total — JLCPCB SLA Knobs + Home ASA/PETG Enclosure", "dprint_sla", "dtot_sla"),
    ):
        ws.cell(row=r, column=3, value=label).font = BOLD_FONT
        for col_idx in range(1, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = GREEN_FILL
            ws.cell(row=r, column=col_idx).border = CELL_BORDER
        for col_idx in (13, 16):
            col_let = get_column_letter(col_idx)
            c = ws.cell(
                row=r,
                column=col_idx,
                value=(
                    f"={col_let}{refs['ae_dash_sub']}+{col_let}{refs['ae_shared_sub']}"
                    f"+{col_let}{refs[pr_key]}+{col_let}{refs['dman_sub']}+{col_let}{refs['dash_shared_loc_sub']}"
                ),
            )
            c.font = BOLD_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
        ws.row_dimensions[r].height = 22
        refs[out_key] = r
        r += 1

    r += 1
    # Tab 3 Actual Spend Totals (in Actual Cost column V)
    cost_col = track_start_col + 3  # V
    cost_let = get_column_letter(cost_col)
    style_section_bar(ws, r, max_col, "DASHBOARD TAB — LIVE ACTUAL SPEND TOTALS (CAD)")
    r += 1
    ws.cell(row=r, column=3, value="Actual Spent — Dashboard-Only Lines (Excl. Shared AE & Shared Local)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = ZEBRA_FILL
        ws.cell(row=r, column=col_idx).border = CELL_BORDER
    c_do = ws.cell(
        row=r,
        column=cost_col,
        value=f"={cost_let}{refs['ae_dash_sub']}+SUM({cost_let}{dprt_start}:{cost_let}{dprt_end})+{cost_let}{refs['dman_sub']}",
    )
    c_do.font = BOLD_FONT
    c_do.alignment = ALIGN_RIGHT
    c_do.number_format = CAD_FMT
    ws.row_dimensions[r].height = 22
    refs["dash_only_act"] = r
    r += 1

    ws.cell(row=r, column=3, value="TOTAL ACTUAL SPENT — ALL DASHBOARD TAB LINES (Incl. Shared)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = GREEN_FILL
        ws.cell(row=r, column=col_idx).border = TOP_THIN_BOTTOM_DOUBLE
    c_dall = ws.cell(
        row=r,
        column=cost_col,
        value=f"={cost_let}{refs['dash_only_act']}+{cost_let}{refs['ae_shared_sub']}+{cost_let}{refs['dash_shared_loc_sub']}",
    )
    c_dall.font = BOLD_FONT
    c_dall.alignment = ALIGN_RIGHT
    c_dall.number_format = CAD_FMT
    ws.row_dimensions[r].height = 24
    refs["dash_all_act"] = r

    widths = apply_tracking_col_widths(
        {
            1: 11,
            2: 22,
            3: 48,
            4: 44,
            5: 22,
            6: 22,
            7: 10,
            8: 10,
            9: 13,
            10: 11,
            11: 8,
            12: 9,
            13: 12,
            14: 8,
            15: 9,
            16: 12,
            17: 24,
            18: 54,
        },
        track_start_col,
    )
    set_col_widths(ws, widths)
    return refs


def link_tab4_nonshared_mirrors(cart_info: dict, stick_refs: dict, dash_refs: dict) -> None:
    """Mirror Stick-Only & Dash-Only AE purchase tracking from Tabs 2 & 3 back onto Tab 4."""
    ws4 = cart_info["ws"]
    tab4_track_col = cart_info["track_start_col"]
    cart_rows = cart_info["cart_rows"]
    stick_ae_rows = stick_refs["ae_rows"]
    dash_ae_rows = dash_refs["ae_rows"]
    stick_track_col = stick_refs["track_start_col"]
    dash_track_col = dash_refs["track_start_col"]

    for item in ALIEXPRESS_ITEMS:
        r4 = cart_rows[item.cart_no]
        if item.scope == "Stick":
            write_mirrored_tracking_cells(
                ws4,
                r4,
                tab4_track_col,
                "'Joysticks BOM (1-2-4 Sticks)'",
                stick_ae_rows[item.cart_no],
                stick_track_col,
            )
        elif item.scope == "Dashboard":
            write_mirrored_tracking_cells(
                ws4,
                r4,
                tab4_track_col,
                "'Dashboard BOM (1-2 Units)'",
                dash_ae_rows[item.cart_no],
                dash_track_col,
            )


def build_summary_tab(
    wb: Workbook,
    cart_info: dict,
    stick_refs: dict,
    dash_refs: dict,
) -> None:
    """Build Tab 1: 'Summary & Scenarios' and move it to index 0."""
    ws = wb.create_sheet("Summary & Scenarios", 0)
    ws.views.sheetView[0].showGridLines = True
    max_col = 8  # A..H
    style_banner(
        ws,
        max_col,
        "HEAVYSIM COCKPIT V1 — MULTI-RIG BOM & COST SCENARIO WORKBOOK (CAD, DEC 2026)",
        "100% Formula-Driven Executive Summary & Live Purchase Tracker across 1 / 2 / 4 Sticks & 1 / 2 Dashboards. Zero double-counting.",
    )

    # Legend
    r = 4
    style_section_bar(ws, r, max_col, "COLOR LEGEND & WORKBOOK GUIDE")
    r += 1
    legend_rows = [
        ("Amber / Gold (#FFF3CD)", "Shared / Bulk Pack Savings — Includes 4 Shared AliExpress lines + 4 Shared Local Screws (LOC-SH01..SH04) tracked on Tab 4 & deduplicated.", AMBER_FILL, TAG_AMBER_FONT),
        ("Blue (#EBF5FF)", "Flagged Kit / Alt Reference — M8x35 (cheaper local) + 400pc Brass Inserts & 150pc Nylocs; Tab 4 Sec C lists non-summed individual packs.", BLUE_FILL, TAG_BLUE_FONT),
        ("Peach / Red (#FDE8E8)", "Needs Manual Pick (Non-AliExpress) — 1 SKU per row: M5 Hinges, SPST/SPDT Flat Toggles, 220R, Stick/Dash Local Screws, Sticks-Only USB-C.", RED_FILL, TAG_RED_FONT),
        ("Green (#E8F5E9)", "Formula-Verified Subtotals & Scenario Totals — Linked live across all 4 tabs (+ Teal Cols on Tabs 2-4 for Purchase Tracking).", GREEN_FILL, BOLD_FONT),
    ]
    for tag, desc, fill, font in legend_rows:
        c1 = ws.cell(row=r, column=1, value=tag)
        c1.font = font
        c1.fill = fill
        c1.alignment = ALIGN_CENTER
        c1.border = CELL_BORDER
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=max_col)
        c2 = ws.cell(row=r, column=2, value=desc)
        c2.font = BODY_FONT
        c2.fill = fill
        c2.alignment = ALIGN_LEFT
        for col_idx in range(2, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = fill
            ws.cell(row=r, column=col_idx).border = CELL_BORDER
        ws.row_dimensions[r].height = 20
        r += 1

    r += 1
    # Table 1: AliExpress Cart Reconciliation (38 Verified Lines)
    style_section_bar(ws, r, max_col, "1. VERIFIED ALIEXPRESS CART RECONCILIATION (38 Cart Lines, CAD)")
    r += 1
    t1_headers = [
        "AliExpress Cart Segment",
        "1 Stick",
        "2 Sticks",
        "4 Sticks",
        "1 Dash",
        "2 Dash",
        "1 Rig (2S+1D)",
        "2 Rigs (4S+2D)",
    ]
    for col_idx, h in enumerate(t1_headers, start=1):
        c = ws.cell(row=r, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = NAVY_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.row_dimensions[r].height = 24
    r += 1

    cart_sheet = "'Shared Bulk & Cart Ref'"
    t1_rows = [
        ("Stick-Only AliExpress Lines (18 lines)", cart_info["ae_stick_row"], ZEBRA_FILL, BODY_FONT),
        ("Dashboard-Only AliExpress Lines (16 lines)", cart_info["ae_dash_row"], WHITE_FILL, BODY_FONT),
        ("Shared Sticks + Dashboard Lines (4 lines)", cart_info["ae_shared_row"], AMBER_FILL, BOLD_FONT),
        ("TOTAL ALIEXPRESS CART (All 38 Lines, Deduplicated)", cart_info["ae_tot_row"], GREEN_FILL, BOLD_FONT),
    ]
    ae_total_row = r + 3
    for idx, (lbl, src_r, fill, font) in enumerate(t1_rows):
        c0 = ws.cell(row=r, column=1, value=lbl)
        c0.font = font
        c0.fill = fill
        c0.alignment = ALIGN_LEFT
        c0.border = TOTAL_BORDER if idx == 3 else CELL_BORDER
        col_map = [
            (2, "S"),  # 1S
            (3, "T"),  # 2S
            (4, "U"),  # 4S
            (5, "V"),  # 1D
            (6, "W"),  # 2D
            (7, "O"),  # 1 Rig
            (8, "R"),  # 2 Rigs
        ]
        for dst_c, src_let in col_map:
            c = ws.cell(row=r, column=dst_c, value=f"={cart_sheet}!{src_let}{src_r}")
            c.font = font
            c.fill = fill
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
            c.border = TOTAL_BORDER if idx == 3 else CELL_BORDER
        ws.row_dimensions[r].height = 22
        r += 1

    ws.cell(row=r, column=1, value="Savings from Sharing 4 AE Lines Across Sticks + Dash").font = TAG_AMBER_FONT
    ws.cell(row=r, column=1).fill = AMBER_FILL
    ws.cell(row=r, column=1).border = CELL_BORDER
    for col_idx in range(2, 7):
        ws.cell(row=r, column=col_idx, value="—").alignment = ALIGN_CENTER
        ws.cell(row=r, column=col_idx).fill = AMBER_FILL
        ws.cell(row=r, column=col_idx).border = CELL_BORDER
    c_1r_sav = ws.cell(row=r, column=7, value=f"=C{ae_total_row-1}+E{ae_total_row-1}-G{ae_total_row-1}")
    c_1r_sav.font = TAG_AMBER_FONT
    c_1r_sav.fill = AMBER_FILL
    c_1r_sav.alignment = ALIGN_RIGHT
    c_1r_sav.number_format = CAD_FMT
    c_1r_sav.border = CELL_BORDER
    c_2r_sav = ws.cell(row=r, column=8, value=f"=D{ae_total_row-1}+F{ae_total_row-1}-H{ae_total_row-1}")
    c_2r_sav.font = TAG_AMBER_FONT
    c_2r_sav.fill = AMBER_FILL
    c_2r_sav.alignment = ALIGN_RIGHT
    c_2r_sav.number_format = CAD_FMT
    c_2r_sav.border = CELL_BORDER
    ws.row_dimensions[r].height = 21
    r += 1

    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=max_col)
    rec = ws.cell(
        row=r,
        column=1,
        value=(
            "Reconciliation: 1-Rig (2 Sticks + 1 Dash) AliExpress cart formula sum = C$439.49 (C$432.85 items + C$6.64 ship on Item #11) "
            "vs C$445.69 earlier cart snapshot (C$6.20 FX/listing delta)."
        ),
    )
    rec.font = TAG_MUTED_FONT
    rec.fill = ZEBRA_FILL
    rec.alignment = ALIGN_LEFT
    ws.row_dimensions[r].height = 22
    r += 2

    # Table 2: Complete Build Scenarios Matrix (All-In Costs)
    style_section_bar(ws, r, max_col, "2. COMPLETE BUILD SCENARIOS MATRIX (ALL-IN CAD: AliExpress + JLCPCB PCBAs + 3D Prints + Local Hardware)")
    r += 1
    t2_headers = [
        "Build Scenario (Click Tabs 2-4 for Line-Item Details)",
        "1 Stick\n(Standalone)",
        "2 Sticks\n(No Dash)",
        "4 Sticks\n(No Dash)",
        "1 Dash\n(Standalone)",
        "2 Dash\n(Standalone)",
        "1 Rig\n(2S + 1D)",
        "2 Rigs\n(4S + 2D)",
    ]
    for col_idx, h in enumerate(t2_headers, start=1):
        c = ws.cell(row=r, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = NAVY_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.row_dimensions[r].height = 28
    r += 1

    jb = "'Joysticks BOM (1-2-4 Sticks)'"
    db = "'Dashboard BOM (1-2 Units)'"
    ae_tot_r = cart_info["ae_tot_row"]
    sh_loc_tot_r = cart_info["shared_local_tot_row"]

    def rig_formula(stick_col: str, dash_col: str, rig_tab4_col: str, spr_key: str, dpr_key: str, has_bat: bool) -> str:
        parts = [
            f"{cart_sheet}!{rig_tab4_col}{ae_tot_r}",
            f"{jb}!{stick_col}{stick_refs['pcb_sub']}",
            f"{jb}!{stick_col}{stick_refs[spr_key]}",
            f"{jb}!{stick_col}{stick_refs['stick_loc_screws_sub']}",
            f"{db}!{dash_col}{dash_refs[dpr_key]}",
            f"{db}!{dash_col}{dash_refs['dman_sub']}",
            f"{cart_sheet}!{rig_tab4_col}{sh_loc_tot_r}",
        ]
        if has_bat:
            parts.append(f"{jb}!{stick_col}{stick_refs['bat_sub']}")
        return "=" + "+".join(parts)

    scenarios = [
        (
            "1. Wired Day-1 — Zero-SLS Home Print (PA-CF/PETG-CF + ASA) [BEST VALUE]",
            "tot_wired_home",
            "dtot_home",
            "print_home",
            "dprint_home",
            False,
            AMBER_FILL,
        ),
        (
            "2. Full Wireless (+21700) — Zero-SLS Home Print",
            "tot_wire_home",
            "dtot_home",
            "print_home",
            "dprint_home",
            True,
            WHITE_FILL,
        ),
        (
            "3. Wired Day-1 — Smart Minimal SLS (4 critical parts) + Home FDM",
            "tot_wired_smart",
            "dtot_home",
            "print_smart",
            "dprint_home",
            False,
            ZEBRA_FILL,
        ),
        (
            "4. Full Wireless (+21700) — Smart Minimal SLS + Home FDM",
            "tot_wire_smart",
            "dtot_home",
            "print_smart",
            "dprint_home",
            True,
            WHITE_FILL,
        ),
        (
            "5. Wired Day-1 — Full JLCPCB SLS+SLA + Home FDM",
            "tot_wired_full",
            "dtot_sla",
            "print_full",
            "dprint_sla",
            False,
            ZEBRA_FILL,
        ),
        (
            "6. Full Wireless (+21700) — Full JLCPCB SLS+SLA + Home FDM",
            "tot_wire_full",
            "dtot_sla",
            "print_full",
            "dprint_sla",
            True,
            GREEN_FILL,
        ),
    ]

    scen1_row = r
    for s_label, s_tot_key, d_tot_key, spr_key, dpr_key, has_bat, fill in scenarios:
        c0 = ws.cell(row=r, column=1, value=s_label)
        c0.font = BOLD_FONT if fill in (AMBER_FILL, GREEN_FILL) else BODY_FONT
        c0.fill = fill
        c0.alignment = ALIGN_LEFT
        c0.border = CELL_BORDER
        row_formulas = {
            2: f"={jb}!M{stick_refs[s_tot_key]}",
            3: f"={jb}!P{stick_refs[s_tot_key]}",
            4: f"={jb}!S{stick_refs[s_tot_key]}",
            5: f"={db}!M{dash_refs[d_tot_key]}",
            6: f"={db}!P{dash_refs[d_tot_key]}",
            7: rig_formula("P", "M", "O", spr_key, dpr_key, has_bat),
            8: rig_formula("S", "P", "R", spr_key, dpr_key, has_bat),
        }
        for col_idx, f_str in row_formulas.items():
            c = ws.cell(row=r, column=col_idx, value=f_str)
            c.font = BOLD_FONT if col_idx in (7, 8) or fill in (AMBER_FILL, GREEN_FILL) else BODY_FONT
            c.fill = fill
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
            c.border = CELL_BORDER
        ws.row_dimensions[r].height = 24
        r += 1

    r += 1
    # Table 3: Cost Breakdown for 1-Rig & 2-Rig Baseline (Wired Day-1 vs Full Wireless, Home Print)
    style_section_bar(ws, r, max_col, "3. SUBSYSTEM BREAKDOWN — 1 RIG (2S+1D) vs 2 RIGS (4S+2D) [ZERO-SLS HOME PRINT BASELINE]")
    r += 1
    t3_headers = ["Subsystem", "1 Rig (2S+1D)", "2 Rigs (4S+2D)", "Notes"]
    for col_idx, h in enumerate(t3_headers, start=1):
        c = ws.cell(row=r, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = SUBHEADER_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=max_col)
    for col_idx in range(4, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = SUBHEADER_FILL
        ws.cell(row=r, column=col_idx).border = CELL_BORDER
    ws.row_dimensions[r].height = 24
    r += 1

    bd_start = r
    breakdown_rows = [
        (
            "AliExpress Cart (All 38 Lines, Deduplicated)",
            f"={cart_sheet}!O{ae_tot_r}",
            f"={cart_sheet}!R{ae_tot_r}",
            "Includes DevKitC-1, Waveshare 7in, hub, bearings, N52 magnets, MT6701 ICs, console controls, shared fasteners.",
            WHITE_FILL,
        ),
        (
            "JLCPCB Stick PCBAs (main_ctrl + grip_ctrl + pod minus U1)",
            f"={jb}!P{stick_refs['pcb_sub']}",
            f"={jb}!S{stick_refs['pcb_sub']}",
            "1 Rig uses 2-pc batches + 10 pods; 2 Rigs uses 5-pc batches + 20 pods (incl. 1 spare controller/grip + 4 pods).",
            AMBER_FILL,
        ),
        (
            "3D Printing (Zero-SLS Home Print PA-CF/PETG-CF + ASA)",
            f"={jb}!P{stick_refs['print_home']}+{db}!M{dash_refs['dprint_home']}",
            f"={jb}!S{stick_refs['print_home']}+{db}!P{dash_refs['dprint_home']}",
            "~C$20/stick @ 2S, ~C$17/stick @ 4S + ~C$20/dash. Add Smart Minimal SLS or Full SLS+SLA delta from Table 2.",
            ZEBRA_FILL,
        ),
        (
            "Stick-Only & Dash-Only Local Hardware (LOC-S01..S03 + LOC-D01..D07)",
            f"={jb}!P{stick_refs['stick_loc_screws_sub']}+{db}!M{dash_refs['dman_sub']}",
            f"={jb}!S{stick_refs['stick_loc_screws_sub']}+{db}!P{dash_refs['dman_sub']}",
            "M5 friction hinges, SPST & SPDT <=15mm flat-paddle toggles, 220R resistor, M3x20, M4x10 nylon-tip, M5x12/16/20, M6x35. (Excludes LOC-S04 USB-C).",
            RED_FILL,
        ),
        (
            "Shared Local Screws (LOC-SH01..SH04, Deduplicated Across Sticks + Dash)",
            f"={cart_sheet}!O{sh_loc_tot_r}",
            f"={cart_sheet}!R{sh_loc_tot_r}",
            "M3x6 SHCS, M3x8 CSK, M3x10 SHCS, M4x10 SHCS bought once across Sticks + Dash (saves C$14.00/rig vs buying separately).",
            AMBER_FILL,
        ),
    ]
    for lbl, f1, f2, note, fill in breakdown_rows:
        ws.cell(row=r, column=1, value=lbl).font = BODY_FONT
        ws.cell(row=r, column=1).fill = fill
        ws.cell(row=r, column=1).alignment = ALIGN_LEFT
        ws.cell(row=r, column=1).border = CELL_BORDER
        for col_idx, f_str in ((2, f1), (3, f2)):
            c = ws.cell(row=r, column=col_idx, value=f_str)
            c.font = BOLD_FONT
            c.fill = fill
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
            c.border = CELL_BORDER
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=max_col)
        cn = ws.cell(row=r, column=4, value=note)
        cn.font = BODY_FONT
        cn.fill = fill
        cn.alignment = ALIGN_LEFT
        for col_idx in range(4, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = fill
            ws.cell(row=r, column=col_idx).border = CELL_BORDER
        ws.row_dimensions[r].height = 24
        r += 1
    bd_end = r - 1

    # Wired Day-1 Total
    ws.cell(row=r, column=1, value="TOTAL — Wired Day-1 (Zero-SLS Home Print)").font = BOLD_FONT
    ws.cell(row=r, column=1).fill = GREEN_FILL
    ws.cell(row=r, column=1).border = TOTAL_BORDER
    for col_idx in (2, 3):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{bd_start}:{col_let}{bd_end})")
        c.font = BOLD_FONT
        c.fill = GREEN_FILL
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
        c.border = TOTAL_BORDER
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=max_col)
    ws.cell(row=r, column=4, value="Matches Scenario 1 above; sticks power & run wired via dashboard L-CHG / R-CHG.").fill = GREEN_FILL
    for col_idx in range(4, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = GREEN_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    ws.row_dimensions[r].height = 22
    wired_tot_row = r
    r += 1

    # Optional Wireless battery add-on
    ws.cell(row=r, column=1, value="+ Optional Wireless Kit (21700 Cells + JST-PH Leads + Contacts)").font = BODY_FONT
    ws.cell(row=r, column=1).fill = WHITE_FILL
    ws.cell(row=r, column=1).border = CELL_BORDER
    for col_idx, f_str in ((2, f"={jb}!P{stick_refs['bat_sub']}"), (3, f"={jb}!S{stick_refs['bat_sub']}")):
        c = ws.cell(row=r, column=col_idx, value=f_str)
        c.font = BODY_FONT
        c.fill = WHITE_FILL
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
        c.border = CELL_BORDER
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=max_col)
    ws.cell(row=r, column=4, value="Add anytime for cordless BLE / 250Hz ESP-NOW sticks.").fill = WHITE_FILL
    for col_idx in range(4, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = WHITE_FILL
        ws.cell(row=r, column=col_idx).border = CELL_BORDER
    ws.row_dimensions[r].height = 22
    bat_row = r
    r += 1

    # Full Wireless Total
    ws.cell(row=r, column=1, value="TOTAL — Full Wireless (Zero-SLS Home Print)").font = BOLD_FONT
    ws.cell(row=r, column=1).fill = GREEN_FILL
    ws.cell(row=r, column=1).border = TOP_THIN_BOTTOM_DOUBLE
    for col_idx in (2, 3):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=r, column=col_idx, value=f"={col_let}{wired_tot_row}+{col_let}{bat_row}")
        c.font = BOLD_FONT
        c.fill = GREEN_FILL
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
        c.border = TOP_THIN_BOTTOM_DOUBLE
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=max_col)
    ws.cell(row=r, column=4, value="Matches Scenario 2 above; complete wireless co-op cockpit.").fill = GREEN_FILL
    for col_idx in range(4, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = GREEN_FILL
        ws.cell(row=r, column=col_idx).border = TOP_THIN_BOTTOM_DOUBLE
    ws.row_dimensions[r].height = 24
    r += 2

    # Table 4: LIVE PURCHASE & SPEND TRACKER
    style_section_bar(ws, r, max_col, "4. LIVE PURCHASE & SPEND TRACKER (Deduplicated Across Stick-Only + Dash-Only + Shared)", AMBER_FILL)
    r += 1
    t4_headers = ["Tracker Metric", "Purchased / Actual", "Total / Target", "% / Notes"]
    for col_idx, h in enumerate(t4_headers, start=1):
        c = ws.cell(row=r, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = TRACK_HEADER_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=max_col)
    for col_idx in range(4, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = TRACK_HEADER_FILL
        ws.cell(row=r, column=col_idx).border = CELL_BORDER
    ws.row_dimensions[r].height = 24
    r += 1

    # Exact canonical non-overlapping Purchased? ranges
    s_chk = get_column_letter(stick_refs["track_start_col"])  # V
    d_chk = get_column_letter(dash_refs["track_start_col"])   # S
    t4_chk = get_column_letter(cart_info["track_start_col"])  # Z

    s1_a, s1_b = stick_refs["s1_range"]
    pcb_a, pcb_b = stick_refs["pcb_range"]
    prt_a, prt_b = stick_refs["prt_range"]
    ls_a, ls_b = stick_refs["stick_screws_range"]
    usbc_r = stick_refs["manual_usbc"]
    bat_a, bat_b = stick_refs["bat_range"]

    d1_a, d1_b = dash_refs["d1_range"]
    dprt_a, dprt_b = dash_refs["dprt_range"]
    dm_a, dm_b = dash_refs["dman_range"]

    ae_a, ae_b = cart_info["ae_start_row"], cart_info["ae_end_row"]
    sh_a, sh_b = cart_info["sh_start_row"], cart_info["sh_end_row"]

    stick_purchased_formula = (
        f"COUNTIF({jb}!{s_chk}{s1_a}:{s_chk}{s1_b},TRUE)"
        f"+COUNTIF({jb}!{s_chk}{pcb_a}:{s_chk}{pcb_b},TRUE)"
        f"+COUNTIF({jb}!{s_chk}{prt_a}:{s_chk}{prt_b},TRUE)"
        f"+COUNTIF({jb}!{s_chk}{ls_a}:{s_chk}{ls_b},TRUE)"
        f"+COUNTIF({jb}!{s_chk}{usbc_r},TRUE)"
        f"+COUNTIF({jb}!{s_chk}{bat_a}:{s_chk}{bat_b},TRUE)"
    )
    dash_purchased_formula = (
        f"COUNTIF({db}!{d_chk}{d1_a}:{d_chk}{d1_b},TRUE)"
        f"+COUNTIF({db}!{d_chk}{dprt_a}:{d_chk}{dprt_b},TRUE)"
        f"+COUNTIF({db}!{d_chk}{dm_a}:{d_chk}{dm_b},TRUE)"
    )
    shared_purchased_formula = (
        f'COUNTIFS({cart_sheet}!$B${ae_a}:$B${ae_b},"Shared",{cart_sheet}!${t4_chk}${ae_a}:${t4_chk}${ae_b},TRUE)'
        f"+COUNTIF({cart_sheet}!{t4_chk}{sh_a}:{t4_chk}{sh_b},TRUE)"
    )

    total_buyable_rows = (
        (s1_b - s1_a + 1)
        + (pcb_b - pcb_a + 1)
        + (prt_b - prt_a + 1)
        + (ls_b - ls_a + 1)
        + 1
        + (bat_b - bat_a + 1)
        + (d1_b - d1_a + 1)
        + (dprt_b - dprt_a + 1)
        + (dm_b - dm_a + 1)
        + 4
        + (sh_b - sh_a + 1)
    )

    # Row: Items Purchased
    items_row = r
    ws.cell(row=r, column=1, value="Items Purchased (Stick-Only + Dash-Only + Shared)").font = BOLD_FONT
    ws.cell(row=r, column=1).fill = WHITE_FILL
    ws.cell(row=r, column=1).alignment = ALIGN_LEFT
    ws.cell(row=r, column=1).border = CELL_BORDER
    c_cnt = ws.cell(row=r, column=2, value=f"={stick_purchased_formula}+{dash_purchased_formula}+{shared_purchased_formula}")
    c_cnt.font = BOLD_FONT
    c_cnt.fill = WHITE_FILL
    c_cnt.alignment = ALIGN_RIGHT
    c_cnt.number_format = INT_FMT
    c_cnt.border = CELL_BORDER
    c_tot_cnt = ws.cell(row=r, column=3, value=total_buyable_rows)
    c_tot_cnt.font = BODY_FONT
    c_tot_cnt.fill = WHITE_FILL
    c_tot_cnt.alignment = ALIGN_RIGHT
    c_tot_cnt.number_format = INT_FMT
    c_tot_cnt.border = CELL_BORDER
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=max_col)
    c_pct = ws.cell(row=r, column=4, value=f"=IF(C{r}>0,B{r}/C{r},0)")
    c_pct.font = BOLD_FONT
    c_pct.fill = WHITE_FILL
    c_pct.alignment = ALIGN_LEFT
    c_pct.number_format = PCT_FMT
    for col_idx in range(4, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = WHITE_FILL
        ws.cell(row=r, column=col_idx).border = CELL_BORDER
    ws.row_dimensions[r].height = 24
    r += 1

    # Spend breakdown rows + Actual Spent to Date
    s_cost_let = get_column_letter(stick_refs["track_start_col"] + 3)  # Y
    d_cost_let = get_column_letter(dash_refs["track_start_col"] + 3)   # V
    t4_cost_let = get_column_letter(cart_info["track_start_col"] + 3)  # AC

    spend_sub_rows = [
        (
            "  • Stick-Only Actual Spent (AE + PCBAs + Print + Stick Local + Battery)",
            f"={jb}!{s_cost_let}{stick_refs['stick_only_act']}",
            ZEBRA_FILL,
            "Editable in Tab 2 Col Y (excl. Shared AE & Shared Local).",
        ),
        (
            "  • Dashboard-Only Actual Spent (AE + Print + Dash Local)",
            f"={db}!{d_cost_let}{dash_refs['dash_only_act']}",
            WHITE_FILL,
            "Editable in Tab 3 Col V (excl. Shared AE & Shared Local).",
        ),
        (
            "  • Shared Actual Spent (4 Shared AE Lines + 4 Shared Local Screws)",
            f"={cart_sheet}!{t4_cost_let}{cart_info['ae_shared_row']}+{cart_sheet}!{t4_cost_let}{cart_info['shared_local_tot_row']}",
            AMBER_FILL,
            "Editable in Tab 4 Col AC (deduplicated across Sticks + Dash).",
        ),
    ]
    sp_start = r
    for lbl, f_str, fill, note in spend_sub_rows:
        ws.cell(row=r, column=1, value=lbl).font = BODY_FONT
        ws.cell(row=r, column=1).fill = fill
        ws.cell(row=r, column=1).alignment = ALIGN_LEFT
        ws.cell(row=r, column=1).border = CELL_BORDER
        c_val = ws.cell(row=r, column=2, value=f_str)
        c_val.font = BODY_FONT
        c_val.fill = fill
        c_val.alignment = ALIGN_RIGHT
        c_val.number_format = CAD_FMT
        c_val.border = CELL_BORDER
        c_dash = ws.cell(row=r, column=3, value="—")
        c_dash.font = TAG_MUTED_FONT
        c_dash.fill = fill
        c_dash.alignment = ALIGN_CENTER
        c_dash.border = CELL_BORDER
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=max_col)
        cn = ws.cell(row=r, column=4, value=note)
        cn.font = TAG_MUTED_FONT
        cn.fill = fill
        cn.alignment = ALIGN_LEFT
        for col_idx in range(4, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = fill
            ws.cell(row=r, column=col_idx).border = CELL_BORDER
        ws.row_dimensions[r].height = 22
        r += 1
    sp_end = r - 1

    # Actual Spent to Date (CAD)
    actual_tot_row = r
    ws.cell(row=r, column=1, value="Actual Spent to Date (CAD, Deduplicated)").font = BOLD_FONT
    ws.cell(row=r, column=1).fill = GREEN_FILL
    ws.cell(row=r, column=1).alignment = ALIGN_LEFT
    ws.cell(row=r, column=1).border = TOTAL_BORDER
    c_act = ws.cell(row=r, column=2, value=f"=SUM(B{sp_start}:B{sp_end})")
    c_act.font = BOLD_FONT
    c_act.fill = GREEN_FILL
    c_act.alignment = ALIGN_RIGHT
    c_act.number_format = CAD_FMT
    c_act.border = TOTAL_BORDER
    c_pct_budget = ws.cell(row=r, column=3, value=f"=IF(G{scen1_row}>0,B{r}/G{scen1_row},0)")
    c_pct_budget.font = BOLD_FONT
    c_pct_budget.fill = GREEN_FILL
    c_pct_budget.alignment = ALIGN_RIGHT
    c_pct_budget.number_format = PCT_FMT
    c_pct_budget.border = TOTAL_BORDER
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=max_col)
    cn = ws.cell(row=r, column=4, value="Col C shows % of 1-Rig Wired Zero-SLS budget spent to date.")
    cn.font = BODY_FONT
    cn.fill = GREEN_FILL
    cn.alignment = ALIGN_LEFT
    for col_idx in range(4, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = GREEN_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    ws.row_dimensions[r].height = 24
    r += 1

    # Remaining Est. vs 1-Rig & 2-Rig Wired Zero-SLS
    rem_rows = [
        (
            "Remaining Est. vs 1-Rig Wired Zero-SLS",
            f"=G{scen1_row}-B{actual_tot_row}",
            f"=G{scen1_row}",
            "1-Rig Wired Zero-SLS Est. (Col C) minus Actual Spent to Date.",
        ),
        (
            "Remaining Est. vs 2-Rig Wired Zero-SLS",
            f"=H{scen1_row}-B{actual_tot_row}",
            f"=H{scen1_row}",
            "2-Rig Wired Zero-SLS Est. (Col C) minus Actual Spent to Date.",
        ),
    ]
    for lbl, rem_f, target_f, note in rem_rows:
        ws.cell(row=r, column=1, value=lbl).font = BOLD_FONT
        ws.cell(row=r, column=1).fill = WHITE_FILL
        ws.cell(row=r, column=1).alignment = ALIGN_LEFT
        ws.cell(row=r, column=1).border = CELL_BORDER
        c_rem = ws.cell(row=r, column=2, value=rem_f)
        c_rem.font = BOLD_FONT
        c_rem.fill = WHITE_FILL
        c_rem.alignment = ALIGN_RIGHT
        c_rem.number_format = CAD_FMT
        c_rem.border = CELL_BORDER
        c_tgt = ws.cell(row=r, column=3, value=target_f)
        c_tgt.font = BODY_FONT
        c_tgt.fill = WHITE_FILL
        c_tgt.alignment = ALIGN_RIGHT
        c_tgt.number_format = CAD_FMT
        c_tgt.border = CELL_BORDER
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=max_col)
        cn = ws.cell(row=r, column=4, value=note)
        cn.font = TAG_MUTED_FONT
        cn.fill = WHITE_FILL
        cn.alignment = ALIGN_LEFT
        for col_idx in range(4, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = WHITE_FILL
            ws.cell(row=r, column=col_idx).border = CELL_BORDER
        ws.row_dimensions[r].height = 22
        r += 1

    set_col_widths(
        ws,
        {
            1: 58,
            2: 16,
            3: 16,
            4: 14,
            5: 14,
            6: 14,
            7: 16,
            8: 16,
        },
    )


def main() -> None:
    wb = Workbook()
    default_ws = wb.active

    cart_info = build_shared_bulk_cart_ref(wb)
    stick_refs = build_joysticks_bom(wb, cart_info)
    dash_refs = build_dashboard_bom(wb, cart_info)
    link_tab4_nonshared_mirrors(cart_info, stick_refs, dash_refs)
    build_summary_tab(wb, cart_info, stick_refs, dash_refs)

    wb.remove(default_ws)
    wb._sheets = [
        wb["Summary & Scenarios"],
        wb["Joysticks BOM (1-2-4 Sticks)"],
        wb["Dashboard BOM (1-2 Units)"],
        wb["Shared Bulk & Cart Ref"],
    ]

    output_path = Path(__file__).resolve().parent / "HeavySim_Cockpit_BOM.xlsx"
    wb.save(output_path)
    print(f"Generated {output_path.name} with sheets: {wb.sheetnames}")


if __name__ == "__main__":
    main()
