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


ALIEXPRESS_ITEMS: tuple[AliExpressItem, ...] = (
    AliExpressItem(
        cart_no=1,
        scope="Dashboard",
        category="Display",
        name="Waveshare ESP32-S3-Touch-LCD-7 (With Touch, 800x480, 345 nits, 8MB Flash/8MB PSRAM)",
        url="https://www.aliexpress.com/item/1005009051165419.html",
        tier="Std (Free ship)",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=65.38,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="345-nit 8MB Flash/8MB PSRAM model; Choice alt item 1005008003470864 is C$83.68. Plug hub into USB port (NOT UART).",
    ),
    AliExpressItem(
        cart_no=2,
        scope="Dashboard",
        category="Dashboard MCU",
        name="ESP32-S3-DevKitC-1 (N16R8, pre-soldered headers)",
        url="https://www.aliexpress.com/item/1005013182996380.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=13.29,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Zip-tie mounts in console_devkit_cradle; avoids extra main_controller PCBA (~C$65-100 saved). Plug into USB OTG port.",
    ),
    AliExpressItem(
        cart_no=3,
        scope="Stick",
        category="Sensors",
        name="MT6701CT-STD Magnetic Encoder ICs (SOP-8 bare)",
        url="https://www.aliexpress.com/item/1005009198260802.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=12.28,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 2 sticks",
        highlight="amber",
        notes="10-pack covers 2 sticks (8 used + 2 spares); 2 packs cover 4 sticks (16 used + 4 spares). Hand-solder on Economic PCBA minus U1.",
    ),
    AliExpressItem(
        cart_no=4,
        scope="Dashboard",
        category="USB-C Hub",
        name="RSHTECH Slim 4-Port USB-C 3.2 Hub (Space Gray)",
        url="https://www.aliexpress.com/item/1005006997291414.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=19.99,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Mounts inside 324x140mm console_housing feeding DevKitC-1, Waveshare 7in, L-CHG, and R-CHG.",
    ),
    AliExpressItem(
        cart_no=5,
        scope="Dashboard",
        category="USB-C Bulkheads",
        name="Panel-Mount USB-C Female 90-deg Pigtails (28mm M3, 30cm 3A)",
        url="https://www.aliexpress.com/item/1005008953133575.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=4,
        pack_size=1,
        pack_price_cad=7.23,
        extra_ship_cad=0.0,
        tag="4/Dash (C$28.92)",
        highlight="none",
        notes="Populates 4 recessed rear I/O ports: L-CHG, PC-LINK, 5V-PWR, R-CHG (28mm M3 flange pitch).",
    ),
    AliExpressItem(
        cart_no=6,
        scope="Dashboard",
        category="USB-C Cables",
        name="Short 20cm USB-C to USB-C Cables",
        url="https://www.aliexpress.com/item/1005010471528614.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=2,
        pack_size=1,
        pack_price_cad=4.71,
        extra_ship_cad=0.0,
        tag="2/Dash (C$9.42)",
        highlight="none",
        notes="Internal jumpers: Hub -> DevKitC-1 USB (OTG) port and Hub -> Waveshare 7in USB port through rear hinge notch.",
    ),
    AliExpressItem(
        cart_no=7,
        scope="Dashboard",
        category="USB-C Cables",
        name="UGREEN 2m USB-C 3A Host Cable",
        url="https://www.aliexpress.com/item/1005006502574981.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=10.28,
        extra_ship_cad=0.0,
        tag="1-for-1 (Dash Host)",
        highlight="none",
        notes="PC-LINK host cable for dashboard. Note: Sticks wired directly to PC WITHOUT a dashboard need 1 USB-C cable/stick.",
    ),
    AliExpressItem(
        cart_no=8,
        scope="Dashboard",
        category="Console I/O",
        name="PCF8574 I2C I/O Expander Module (0x20)",
        url="https://www.aliexpress.com/item/1005007138184075.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=2.11,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Reads panel switches (Master, Start, E-Stop, Lights, 3-Way x2, Quick, Ign) at 100kHz I2C. Verify onboard pull-ups.",
    ),
    AliExpressItem(
        cart_no=9,
        scope="Dashboard",
        category="Console Wiring",
        name="Female-to-Female DuPont Jumpers (20cm, 40-pin ribbon)",
        url="https://www.aliexpress.com/item/32966292996.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=15,
        pack_size=40,
        pack_price_cad=3.75,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 2 Dash",
        highlight="amber",
        notes="40-wire ribbon covers BOTH 1 and 2 dashboards (15 wires used/dash, 10 spares at 2 dashboards).",
    ),
    AliExpressItem(
        cart_no=10,
        scope="Stick",
        category="Cables",
        name="JST-GH 1.25mm 5-Pin Double-Ended Silicone (15cm, 5pcs/lot)",
        url="https://www.aliexpress.com/item/1005008927483634.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=5,
        pack_price_cad=8.12,
        extra_ship_cad=0.0,
        tag="BULK: 2pks=2S / 4pks=4S",
        highlight="amber",
        notes="4/stick (2 gimbal MT6701 + 2 grip thumb rollers). 2 packs (10pcs) cover 2 sticks; 4 packs (20pcs) cover 4 sticks.",
    ),
    AliExpressItem(
        cart_no=11,
        scope="Stick",
        category="Cables",
        name="JST-GH 1.25mm 8-Pin Double-Ended Silicone (20cm, 10pcs/lot)",
        url="https://www.aliexpress.com/item/1005005686549763.html",
        tier="Std (+C$6.64 ship)",
        qty_stick=1,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=8.63,
        extra_ship_cad=6.64,
        tag="BULK: 1 pack / 1-10 Sticks",
        highlight="amber",
        notes="10pcs/lot (C$8.63 + C$6.64 ship = C$15.27): 1 pack covers 1, 2, AND 4+ sticks down the 10mm hollow gimbal shaft.",
    ),
    AliExpressItem(
        cart_no=12,
        scope="Stick",
        category="Cables",
        name="JST-GH 1.25mm 2-Pin Single-Ended Pigtails (15cm, 5pcs/lot)",
        url="https://www.aliexpress.com/item/1005008927483634.html",
        tier="Choice",
        qty_stick=5,
        qty_dash=0,
        pack_size=5,
        pack_price_cad=5.58,
        extra_ship_cad=0.0,
        tag="1 pack / stick",
        highlight="none",
        notes="5/stick connects grip tactile switches + index trigger to grip_control_pcb J_SW1..J_SW5.",
    ),
    AliExpressItem(
        cart_no=13,
        scope="Stick",
        category="Bearings",
        name="F608-2RS Flanged Bearings (8x22x7mm, 10pcs)",
        url="https://www.aliexpress.com/item/1005009884662205.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=12.28,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-2 Sticks",
        highlight="amber",
        notes="4 flanged bearings/gimbal. 1 pack (10pcs) covers 1 or 2 sticks; 2 packs (20pcs) cover 4 sticks with 4 spares.",
    ),
    AliExpressItem(
        cart_no=14,
        scope="Stick",
        category="Bearings",
        name="625-2RS Cam Follower Bearings (5x16x5mm, 10pcs)",
        url="https://www.aliexpress.com/item/1005006035549112.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=15.99,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Sticks",
        highlight="amber",
        notes="2/stick on M5x20mm cam_arm pivots. 1 pack (10pcs) covers 1, 2, AND 4 sticks (8 used + 2 spares).",
    ),
    AliExpressItem(
        cart_no=15,
        scope="Stick",
        category="Bearings",
        name="F683ZZ Flanged Micro Bearings (3x7x3mm, 10pcs)",
        url="https://www.aliexpress.com/item/1005006460368683.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=17.78,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-2 Sticks",
        highlight="amber",
        notes="2 inside each thumb_roller_wheel (4/stick). 1 pack covers 1 or 2 sticks; 2 packs cover 4 sticks with 4 spares.",
    ),
    AliExpressItem(
        cart_no=16,
        scope="Stick",
        category="Magnets",
        name="6x2.5mm Diametrically Magnetized N52 Magnets (10pcs)",
        url="https://www.aliexpress.com/item/1005012000796092.html",
        tier="Std (Free ship)",
        qty_stick=4,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=28.79,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-2 Sticks",
        highlight="amber",
        notes="CRITICAL: must be DIAMETRIC (radial), NOT axial! 1 pack covers 1 or 2 sticks; 2 packs cover 4 sticks.",
    ),
    AliExpressItem(
        cart_no=17,
        scope="Stick",
        category="Springs",
        name="Extension Springs 8x25x1.0mm (5pcs/lot)",
        url="https://www.aliexpress.com/item/1005006443954280.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=5,
        pack_price_cad=5.79,
        extra_ship_cad=0.0,
        tag="1p=1S / 2p=2S / 4p=4S",
        highlight="none",
        notes="4/gimbal anchored on M4 bolts into brass inserts. 1 pack/stick (+1 spare/pack).",
    ),
    AliExpressItem(
        cart_no=18,
        scope="Stick",
        category="Springs",
        name="Torsion Springs 0.5mm ~6mm OD 180-deg (5pcs/lot)",
        url="https://www.aliexpress.com/item/1005005916364357.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=5,
        pack_price_cad=5.53,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-2 Sticks",
        highlight="amber",
        notes="1 per proportional thumb roller (2/stick). 1 pack covers 1 or 2 sticks; 2 packs cover 4 sticks.",
    ),
    AliExpressItem(
        cart_no=19,
        scope="Stick",
        category="Grip Switches",
        name="6x6x5mm Tactile Pushbuttons (50pcs)",
        url="https://www.aliexpress.com/item/32873398324.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=0,
        pack_size=50,
        pack_price_cad=3.18,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-12 Sticks",
        highlight="amber",
        notes="3 thumb + 1 pinky per grip (4/stick). 1 pack (50pcs) covers 1, 2, AND 4+ sticks with huge spares.",
    ),
    AliExpressItem(
        cart_no=20,
        scope="Stick",
        category="Grip Switches",
        name="KW11-3Z-1 Mini Lever Microswitches (10pcs)",
        url="https://www.aliexpress.com/item/1005008554327800.html",
        tier="Choice",
        qty_stick=1,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=3.82,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-10 Sticks",
        highlight="amber",
        notes="Index trigger switch (1/stick). 1 pack (10pcs) covers 1, 2, AND 4+ sticks.",
    ),
    AliExpressItem(
        cart_no=21,
        scope="Dashboard",
        category="Console Controls",
        name="WH148 16mm B10K Linear Potentiometer",
        url="https://www.aliexpress.com/item/1005006749836985.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=2,
        pack_size=1,
        pack_price_cad=1.96,
        extra_ship_cad=0.0,
        tag="2/Dash (C$3.92)",
        highlight="none",
        notes="Left Wing friction levers (THR GPIO2 + AUX GPIO5). Tie unused POT3 GPIO4 to GND.",
    ),
    AliExpressItem(
        cart_no=22,
        scope="Dashboard",
        category="Console Controls",
        name="EC11 Rotary Encoder w/ Push (20mm D-shaft, 5pcs)",
        url="https://www.aliexpress.com/item/1005004908084537.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=5,
        pack_price_cad=6.79,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Dash",
        highlight="amber",
        notes="Center Tray CAT RPM dial (GPIO38/39/40). 1 pack (5pcs) covers 1 AND 2 dashboards.",
    ),
    AliExpressItem(
        cart_no=23,
        scope="Dashboard",
        category="Console Controls",
        name="RS1010 3-Pos 1P3T Rotary Selector (5pcs)",
        url="https://www.aliexpress.com/item/1005011634727608.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=5,
        pack_price_cad=7.25,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Dash",
        highlight="amber",
        notes="Center Tray IGN OFF-ACC-ON selector. 1 pack (5pcs) covers 1 AND 2 dashboards.",
    ),
    AliExpressItem(
        cart_no=24,
        scope="Dashboard",
        category="Console Controls",
        name="19mm Green Illuminated Start Pushbutton (3-6V)",
        url="https://www.aliexpress.com/item/1005006477375437.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=5.09,
        extra_ship_cad=0.0,
        tag="1-for-1 (3-6V ONLY)",
        highlight="none",
        notes="CRITICAL: 3-6V LED ONLY (NOT 12V/24V); wire 220-ohm resistor in series on LED.",
    ),
    AliExpressItem(
        cart_no=25,
        scope="Dashboard",
        category="Console Controls",
        name="16mm Amber/Yellow Momentary Pushbutton (3-6V)",
        url="https://www.aliexpress.com/item/1005006477375437.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=4.89,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Center Tray QUICK coupler button (16.2mm cutout).",
    ),
    AliExpressItem(
        cart_no=26,
        scope="Dashboard",
        category="Console Controls",
        name="40mm Red Mushroom E-Stop (22mm mount)",
        url="https://www.aliexpress.com/item/1005006921918648.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=1,
        pack_price_cad=5.45,
        extra_ship_cad=0.0,
        tag="1-for-1",
        highlight="none",
        notes="Right Safety Wing ESTOP (22.2mm panel mount).",
    ),
    AliExpressItem(
        cart_no=27,
        scope="Dashboard",
        category="Console Controls",
        name="12mm Toggle w/ Red Safety Flip-Guard (3pcs)",
        url="https://www.aliexpress.com/item/1005009667863254.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=1,
        pack_size=3,
        pack_price_cad=12.59,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-3 Dash",
        highlight="amber",
        notes="Right Safety Wing MASTER switch. 1 pack (3pcs) covers 1 AND 2 dashboards.",
    ),
    AliExpressItem(
        cart_no=28,
        scope="Shared",
        category="Fasteners",
        name="Brass Heat-Set Inserts Kit M2-M6 (400pcs)",
        url="https://www.aliexpress.com/item/1005012977889924.html",
        tier="Choice",
        qty_stick=40,
        qty_dash=43,
        pack_size=400,
        pack_price_cad=24.91,
        extra_ship_cad=0.0,
        tag="SHARED + FLAGGED KIT",
        highlight="blue",
        notes="FLAGGED KIT (also SHARED Sticks+Dash): 1 kit covers 1 rig (~123 inserts); 2 rigs (~246) may need extra M3x4/M4x6 top-up.",
    ),
    AliExpressItem(
        cart_no=29,
        scope="Stick",
        category="Fasteners (Non-Ferrous)",
        name="Non-Ferrous Nylon M2.5x6mm Screws (55pcs)",
        url="https://www.aliexpress.com/item/1005009390141792.html",
        tier="Choice",
        qty_stick=10,
        qty_dash=0,
        pack_size=55,
        pack_price_cad=3.26,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Sticks",
        highlight="amber",
        notes="Non-magnetic near MT6701 sensors (8 pod screws + 2 grip PCB/stick). 1 pack covers 1, 2, AND 4 sticks.",
    ),
    AliExpressItem(
        cart_no=30,
        scope="Stick",
        category="Fasteners (Non-Ferrous)",
        name="Non-Ferrous Nylon M3x10mm Screws (55pcs)",
        url="https://www.aliexpress.com/item/1005009390141792.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=55,
        pack_price_cad=3.79,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-27 Sticks",
        highlight="amber",
        notes="Magnet shaft stub retention near MT6701. 1 pack covers 1, 2, AND 4 sticks.",
    ),
    AliExpressItem(
        cart_no=31,
        scope="Stick",
        category="Fasteners (Non-Ferrous)",
        name="Non-Ferrous Nylon M3x22mm Screws (55pcs)",
        url="https://www.aliexpress.com/item/1005009390141792.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=55,
        pack_price_cad=4.13,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-27 Sticks",
        highlight="amber",
        notes="Cantilevered thumb roller axles near MT6701. 1 pack covers 1, 2, AND 4 sticks.",
    ),
    AliExpressItem(
        cart_no=32,
        scope="Stick",
        category="Fasteners",
        name="M8x35mm Hex Bolt + Nut + Washers (2 sets/lot)",
        url="https://www.aliexpress.com/item/1005013227214213.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=2,
        pack_price_cad=7.29,
        extra_ship_cad=0.0,
        tag="FLAGGED: Cheaper local",
        highlight="blue",
        notes="FLAGGED OVERPRICED: C$7.29 for 2 sets (~C$3.65/bolt) vs ~C$1/bolt at local hardware store. Clamps cam coupler + plate.",
    ),
    AliExpressItem(
        cart_no=33,
        scope="Shared",
        category="Fasteners",
        name="M3-M8 Nyloc Locknuts Box (150pcs)",
        url="https://www.aliexpress.com/item/1005010425227334.html",
        tier="Choice",
        qty_stick=3,
        qty_dash=8,
        pack_size=150,
        pack_price_cad=13.78,
        extra_ship_cad=0.0,
        tag="SHARED + FLAGGED KIT",
        highlight="blue",
        notes="FLAGGED KIT (also SHARED Sticks+Dash): 1 box covers 1, 2, AND 4+ sticks + dashboards (M3 trigger + M5 cam/hinges).",
    ),
    AliExpressItem(
        cart_no=34,
        scope="Stick",
        category="Fasteners",
        name="PTFE Flat Washers M3 3x7x1mm (10pcs)",
        url="https://www.aliexpress.com/item/1005006053896111.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=4.42,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Sticks",
        highlight="amber",
        notes="Low-friction M3 trigger/roller spacers. 1 pack covers 1, 2, AND 4 sticks.",
    ),
    AliExpressItem(
        cart_no=35,
        scope="Stick",
        category="Fasteners",
        name="PTFE Flat Washers M4 4x9x1mm (10pcs)",
        url="https://www.aliexpress.com/item/1005006053896111.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=0,
        pack_size=10,
        pack_price_cad=4.61,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-5 Sticks",
        highlight="amber",
        notes="Low-friction M4 gimbal/damper spacers. 1 pack covers 1, 2, AND 4 sticks.",
    ),
    AliExpressItem(
        cart_no=36,
        scope="Shared",
        category="Fasteners",
        name="PTFE Flat Washers M5 5x10x1mm (10pcs)",
        url="https://www.aliexpress.com/item/1005006053896111.html",
        tier="Choice",
        qty_stick=2,
        qty_dash=2,
        pack_size=10,
        pack_price_cad=4.72,
        extra_ship_cad=0.0,
        tag="SHARED: 1 pack / 1 Rig",
        highlight="amber",
        notes="M5 cam_arm pivot + console hinge spacers. 1 pack covers 1 Rig (6 used) or 4 sticks-only (8 used); 2 Rigs (12) = 2 packs.",
    ),
    AliExpressItem(
        cart_no=37,
        scope="Dashboard",
        category="Hardware",
        name="Self-Adhesive Silicone Feet 10x3mm (50pcs)",
        url="https://www.aliexpress.com/item/1005006832476105.html",
        tier="Choice",
        qty_stick=0,
        qty_dash=4,
        pack_size=50,
        pack_price_cad=4.41,
        extra_ship_cad=0.0,
        tag="BULK: 1 pack / 1-12 Dash",
        highlight="amber",
        notes="4 corner recesses (<=16mm OD) under 324x140mm console_housing. 1 pack covers 1 AND 2 dashboards.",
    ),
    AliExpressItem(
        cart_no=38,
        scope="Shared",
        category="Hardware",
        name="Nylon Zip Ties 2.5x100mm (100pcs)",
        url="https://www.aliexpress.com/item/4000025524968.html",
        tier="Choice",
        qty_stick=4,
        qty_dash=6,
        pack_size=100,
        pack_price_cad=3.86,
        extra_ship_cad=0.0,
        tag="SHARED: 1 pack / ALL",
        highlight="amber",
        notes="Secures DevKitC-1 in cradle (4 slots) + gimbal harness dressing. 1 pack (100pcs) covers ALL 4 sticks + 2 dashboards.",
    ),
)


# Palette & styles
NAVY_FILL = PatternFill("solid", fgColor="1E293B")
SUBHEADER_FILL = PatternFill("solid", fgColor="334155")
SECTION_FILL = PatternFill("solid", fgColor="E2E8F0")
AMBER_FILL = PatternFill("solid", fgColor="FFF3CD")
RED_FILL = PatternFill("solid", fgColor="FDE8E8")
BLUE_FILL = PatternFill("solid", fgColor="EBF5FF")
GREEN_FILL = PatternFill("solid", fgColor="E8F5E9")
ZEBRA_FILL = PatternFill("solid", fgColor="F8FAFC")
WHITE_FILL = PatternFill("solid", fgColor="FFFFFF")

TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="E2E8F0")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
SECTION_FONT = Font(name="Calibri", size=10, bold=True, color="0F172A")
BODY_FONT = Font(name="Calibri", size=10, color="0F172A")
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

ALIGN_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center", wrap_text=True)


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


def build_shared_bulk_cart_ref(wb: Workbook) -> dict[int, int]:
    """Build Tab 4: 'Shared Bulk & Cart Ref' and return {cart_no: excel_row}."""
    ws = wb.create_sheet("Shared Bulk & Cart Ref")
    ws.views.sheetView[0].showGridLines = True
    max_col = 24  # A..X
    style_banner(
        ws,
        max_col,
        "HEAVYSIM COCKPIT — VERIFIED ALIEXPRESS CART MASTER & SHARED BULK SAVINGS (CAD, DEC 2026)",
        "Single source of truth for all 38 verified AliExpress cart lines. Amber = Shared/Bulk savings; Blue = Flagged overpriced/shared kit.",
    )

    headers = [
        "Cart #",
        "Scope",
        "Category",
        "Item Name & Specification",
        "Tier",
        "AliExpress Link",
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
        "Notes & Sourcing Guidance",
    ]
    header_row = 4
    for col_idx, h in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = NAVY_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.row_dimensions[header_row].height = 30
    ws.freeze_panes = "E5"

    cart_row_map: dict[int, int] = {}
    start_row = 5
    for idx, item in enumerate(ALIEXPRESS_ITEMS):
        r = start_row + idx
        cart_row_map[item.cart_no] = r
        fill = row_fill_for_highlight(item.highlight, idx)

        values = [
            item.cart_no,
            item.scope,
            item.category,
            item.name,
            item.tier,
            f'=HYPERLINK("{item.url}", "Open AliExpress")',
            item.qty_stick,
            item.qty_dash,
            item.pack_size,
            item.pack_price_cad,
            item.extra_ship_cad,
            f"=G{r}*2+H{r}*1",
            f"=CEILING(L{r}/I{r},1)",
            f"=IF(M{r}>0,M{r}*J{r}+K{r},0)",
            f"=G{r}*4+H{r}*2",
            f"=CEILING(O{r}/I{r},1)",
            f"=IF(P{r}>0,P{r}*J{r}+K{r},0)",
            f"=IF(CEILING(G{r}/I{r},1)>0,CEILING(G{r}/I{r},1)*J{r}+K{r},0)",
            f"=IF(CEILING((G{r}*2)/I{r},1)>0,CEILING((G{r}*2)/I{r},1)*J{r}+K{r},0)",
            f"=IF(CEILING((G{r}*4)/I{r},1)>0,CEILING((G{r}*4)/I{r},1)*J{r}+K{r},0)",
            f"=IF(CEILING(H{r}/I{r},1)>0,CEILING(H{r}/I{r},1)*J{r}+K{r},0)",
            f"=IF(CEILING((H{r}*2)/I{r},1)>0,CEILING((H{r}*2)/I{r},1)*J{r}+K{r},0)",
            item.tag,
            item.notes,
        ]
        for col_idx, val in enumerate(values, start=1):
            c = ws.cell(row=r, column=col_idx, value=val)
            c.fill = fill
            c.border = CELL_BORDER
            if col_idx == 6:
                c.font = LINK_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx == 23:
                c.font = tag_font_for_highlight(item.highlight)
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 2, 5):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (7, 8, 9, 12, 13, 15, 16):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (10, 11, 14, 17, 18, 19, 20, 21, 22):
                c.font = BOLD_FONT if col_idx in (14, 17) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        ws.row_dimensions[r].height = 28

    end_row = start_row + len(ALIEXPRESS_ITEMS) - 1  # 42

    # Summary rows (43..47)
    tot_row = end_row + 1  # 43
    ws.cell(row=tot_row, column=4, value="TOTAL — ALL 38 VERIFIED ALIEXPRESS CART LINES").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        c = ws.cell(row=tot_row, column=col_idx)
        c.fill = GREEN_FILL
        c.border = TOP_THIN_BOTTOM_DOUBLE
    for col_idx in (13, 16):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=tot_row, column=col_idx, value=f"=SUM({col_let}{start_row}:{col_let}{end_row})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = INT_FMT
    for col_idx in (14, 17, 18, 19, 20, 21, 22):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=tot_row, column=col_idx, value=f"=SUM({col_let}{start_row}:{col_let}{end_row})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[tot_row].height = 24

    scope_rows = [
        ("Subtotal — Stick-Only AliExpress Lines (18 lines)", "Stick", ZEBRA_FILL),
        ("Subtotal — Dashboard-Only AliExpress Lines (16 lines)", "Dashboard", WHITE_FILL),
        ("Subtotal — Shared Sticks+Dashboard AliExpress Lines (4 lines)", "Shared", AMBER_FILL),
    ]
    for offset, (label, scope_val, s_fill) in enumerate(scope_rows, start=1):
        sr = tot_row + offset
        ws.cell(row=sr, column=4, value=label).font = BOLD_FONT
        for col_idx in range(1, max_col + 1):
            ws.cell(row=sr, column=col_idx).fill = s_fill
            ws.cell(row=sr, column=col_idx).border = CELL_BORDER
        for col_idx in (14, 17, 18, 19, 20, 21, 22):
            col_let = get_column_letter(col_idx)
            c = ws.cell(
                row=sr,
                column=col_idx,
                value=f'=SUMIF($B${start_row}:$B${end_row},"{scope_val}",{col_let}${start_row}:{col_let}${end_row})',
            )
            c.font = BOLD_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
        ws.row_dimensions[sr].height = 21

    note_row = tot_row + 4  # 47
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

    # Table 2: Shared & Bulk-Savings Spotlight (references rows 5..42)
    t2_sec = note_row + 2  # 49
    style_section_bar(
        ws,
        t2_sec,
        14,
        "SHARED & BULK-PACK SAVINGS SPOTLIGHT (Items Where 1 Pack Covers Multiple Units or Sticks + Dashboard)",
        AMBER_FILL,
    )
    t2_hdr = t2_sec + 1  # 50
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
        r = t2_hdr + 1 + b_idx
        src = cart_row_map[item.cart_no]
        fill = BLUE_FILL if item.highlight == "blue" else AMBER_FILL
        vals = [
            f"=A{src}",
            f"=B{src}",
            f"=C{src}",
            f"=D{src}",
            f"=I{src}",
            f"=J{src}",
            f"=L{src}",
            f"=M{src}",
            f"=M{src}*I{src}-L{src}",
            f"=O{src}",
            f"=P{src}",
            f"=P{src}*I{src}-O{src}",
            f"=Q{src}/(G{src}*4+H{src}*2)",
            f"=X{src}",
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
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
        ws.row_dimensions[r].height = 24

    set_col_widths(
        ws,
        {
            1: 8,
            2: 11,
            3: 18,
            4: 48,
            5: 17,
            6: 16,
            7: 10,
            8: 10,
            9: 10,
            10: 12,
            11: 11,
            12: 11,
            13: 9,
            14: 13,
            15: 11,
            16: 9,
            17: 13,
            18: 12,
            19: 12,
            20: 12,
            21: 12,
            22: 12,
            23: 24,
            24: 54,
        },
    )
    return cart_row_map


def build_joysticks_bom(wb: Workbook, cart_row_map: dict[int, int]) -> dict[str, int]:
    """Build Tab 2: 'Joysticks BOM (1-2-4 Sticks)' and return key subtotal row indices."""
    ws = wb.create_sheet("Joysticks BOM (1-2-4 Sticks)")
    ws.views.sheetView[0].showGridLines = True
    max_col = 20  # A..T
    style_banner(
        ws,
        max_col,
        "HEAVYSIM COCKPIT — JOYSTICKS BOM (1, 2, AND 4 STICKS)",
        "AliExpress pricing links to 'Shared Bulk & Cart Ref'. Choose 1 of 3 Print Tiers + optional 21700 wireless battery kit.",
    )

    headers = [
        "Ref #",
        "Category",
        "Item & Engineering Specification",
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
        "Engineering & Sourcing Notes",
    ]
    hdr_row = 4
    for col_idx, h in enumerate(headers, start=1):
        c = ws.cell(row=hdr_row, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = NAVY_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.row_dimensions[hdr_row].height = 28
    ws.freeze_panes = "D5"

    refs: dict[str, int] = {}
    r = 5

    def write_ali_rows(items: list[AliExpressItem], section_label: str, sub_key: str, sub_label: str) -> None:
        nonlocal r
        style_section_bar(ws, r, max_col, section_label)
        r += 1
        sec_start = r
        for idx, item in enumerate(items):
            src = cart_row_map[item.cart_no]
            fill = row_fill_for_highlight(item.highlight, idx)
            vals = [
                f"AE-{item.cart_no:02d}",
                item.category,
                f"='Shared Bulk & Cart Ref'!D{src}",
                f"='Shared Bulk & Cart Ref'!E{src}",
                f'=HYPERLINK("{item.url}", "Open AliExpress")',
                f"='Shared Bulk & Cart Ref'!G{src}",
                f"='Shared Bulk & Cart Ref'!I{src}",
                f"='Shared Bulk & Cart Ref'!J{src}",
                f"='Shared Bulk & Cart Ref'!K{src}",
                f"=F{r}*1",
                f"=CEILING(J{r}/G{r},1)",
                f"=IF(K{r}>0,K{r}*H{r}+I{r},0)",
                f"=F{r}*2",
                f"=CEILING(M{r}/G{r},1)",
                f"=IF(N{r}>0,N{r}*H{r}+I{r},0)",
                f"=F{r}*4",
                f"=CEILING(P{r}/G{r},1)",
                f"=IF(Q{r}>0,Q{r}*H{r}+I{r},0)",
                item.tag,
                item.notes,
            ]
            for col_idx, v in enumerate(vals, start=1):
                c = ws.cell(row=r, column=col_idx, value=v)
                c.fill = fill
                c.border = CELL_BORDER
                if col_idx == 5:
                    c.font = LINK_FONT
                    c.alignment = ALIGN_CENTER
                elif col_idx == 19:
                    c.font = tag_font_for_highlight(item.highlight)
                    c.alignment = ALIGN_CENTER
                elif col_idx in (1, 4):
                    c.font = BODY_FONT
                    c.alignment = ALIGN_CENTER
                elif col_idx in (6, 7, 10, 11, 13, 14, 16, 17):
                    c.font = BODY_FONT
                    c.alignment = ALIGN_RIGHT
                    c.number_format = INT_FMT
                elif col_idx in (8, 9, 12, 15, 18):
                    c.font = BOLD_FONT if col_idx in (12, 15, 18) else BODY_FONT
                    c.alignment = ALIGN_RIGHT
                    c.number_format = CAD_FMT
                else:
                    c.font = BODY_FONT
                    c.alignment = ALIGN_LEFT
            ws.row_dimensions[r].height = 28
            r += 1
        sec_end = r - 1
        # Subtotal
        ws.cell(row=r, column=3, value=sub_label).font = BOLD_FONT
        for col_idx in range(1, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = GREEN_FILL
            ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
        for col_idx in (12, 15, 18):
            col_let = get_column_letter(col_idx)
            c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{sec_start}:{col_let}{sec_end})")
            c.font = BOLD_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
        ws.row_dimensions[r].height = 22
        refs[sub_key] = r
        r += 1

    stick_ali = [it for it in ALIEXPRESS_ITEMS if it.scope == "Stick"]
    shared_ali = [it for it in ALIEXPRESS_ITEMS if it.scope == "Shared"]

    write_ali_rows(
        stick_ali,
        "SECTION 1 — ALIEXPRESS STICK-SPECIFIC PARTS (18 Verified Cart Lines)",
        "ae_stick_sub",
        "Subtotal — AliExpress Stick-Specific Parts",
    )
    write_ali_rows(
        shared_ali,
        "SECTION 2 — ALIEXPRESS SHARED PARTS (Also Used by Dashboard — Deduplicated in Combined Rig Summary)",
        "ae_shared_sub",
        "Subtotal — AliExpress Shared Parts (Standalone Sticks View)",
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
            "JLCPCB Standard",
            "pcb/main_controller/jlcpcb/",
            1,
            5,
            175.80,
            0.0,
            "=F{r}*1",
            "=IF(J{r}<=2,1,1)",
            "=IF(J{r}<=2,140.00,175.80)",
            "=F{r}*2",
            "=IF(M{r}<=2,1,1)",
            "=IF(M{r}<=2,140.00,175.80)",
            "=F{r}*4",
            "=1",
            "=IF(P{r}<=2,140.00,175.80)",
            "BULK: 5-pack = C$35.16/ea",
            "Min batch 2 pcs (~C$140.00); 5-pack (~C$175.80) covers all 4 sticks + 1 spare.",
        ),
        (
            "PCB-02",
            "PCBA (JLCPCB)",
            "grip_control_pcb (36x26mm Economic Top-Side, PCF8574T + 8x JST-GH + HAPTIC pads)",
            "JLCPCB Economic",
            "pcb/grip_control_pcb/jlcpcb/",
            1,
            5,
            77.75,
            0.0,
            "=F{r}*1",
            "=1",
            "=IF(J{r}<=2,57.00,77.75)",
            "=F{r}*2",
            "=1",
            "=IF(M{r}<=2,57.00,77.75)",
            "=F{r}*4",
            "=1",
            "=IF(P{r}<=2,57.00,77.75)",
            "BULK: 5-pack = C$15.55/ea",
            "2-pc batch ~C$57.00; 5-pack C$77.75 covers all 4 grips + 1 spare.",
        ),
        (
            "PCB-03",
            "PCBA (JLCPCB)",
            "mt6701_sensor_pod (18x18mm Economic Top-Side MINUS U1; U1 chips in AE-03 above)",
            "JLCPCB Economic",
            "pcb/mt6701_sensor_pod/jlcpcb/",
            4,
            20,
            42.00,
            0.0,
            "=F{r}*1",
            "=1",
            "=IF(J{r}<=5,29.82,IF(J{r}<=10,30.00,42.00))",
            "=F{r}*2",
            "=1",
            "=IF(M{r}<=5,29.82,IF(M{r}<=10,30.00,42.00))",
            "=F{r}*4",
            "=1",
            "=IF(P{r}<=5,29.82,IF(P{r}<=10,30.00,42.00))",
            "BULK: 20-pack = C$42.00",
            "5-pack minus U1 = C$29.82; 10-pack ~C$30.00; 20-pack ~C$42.00 (covers 16 pods + 4 spares). MT6701CT ICs counted in AE-03.",
        ),
    ]
    for idx, p in enumerate(pcb_rows):
        fill = AMBER_FILL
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
            p[9].format(r=r),
            p[10].format(r=r),
            p[11].format(r=r),
            p[12].format(r=r),
            p[13].format(r=r),
            p[14].format(r=r),
            p[15].format(r=r),
            p[16],
            p[17].format(r=r),
            p[18],
            p[19],
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = fill
            c.border = CELL_BORDER
            if col_idx == 19:
                c.font = TAG_AMBER_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 4):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (6, 7, 10, 11, 13, 14, 16, 17):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (8, 9, 12, 15, 18):
                c.font = BOLD_FONT if col_idx in (12, 15, 18) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        ws.row_dimensions[r].height = 28
        r += 1
    pcb_end = r - 1
    ws.cell(row=r, column=3, value="Subtotal — JLCPCB Stick PCBAs").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = GREEN_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    for col_idx in (12, 15, 18):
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
    print_rows = [
        (
            "PRT-OPT1",
            "3D Print (Home FDM)",
            "Option 1: Zero-SLS Home Print (PA-CF / PETG-CF Core + ASA/PETG Grips, Housings & 0.12mm Caps)",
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
        vals = [
            pr[0],
            pr[1],
            pr[2],
            pr[3],
            pr[4],
            pr[5],
            pr[6],
            pr[7],
            pr[8],
            pr[9],
            pr[10],
            pr[11],
            pr[12],
            pr[13],
            pr[14],
            pr[15],
            pr[16],
            pr[17],
            pr[18],
            pr[19],
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = fill
            c.border = CELL_BORDER
            if col_idx == 19:
                c.font = TAG_AMBER_FONT if idx == 0 else TAG_MUTED_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 4):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (6, 7, 10, 11, 13, 14, 16, 17):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (8, 9, 12, 15, 18):
                c.font = BOLD_FONT if col_idx in (12, 15, 18) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        ws.row_dimensions[r].height = 28
        refs[pr[20]] = r
        r += 1

    # Section 5: Manual-Pick / Local Hardware (Red/Peach highlight)
    style_section_bar(ws, r, max_col, "SECTION 5 — NON-ALIEXPRESS / LOCAL HARDWARE (Needs Manual Pick)", RED_FILL)
    r += 1
    manual_rows = [
        (
            "LOC-S01",
            "Fasteners (Local)",
            "Standard M3/M4/M5/M6 Screws + M4x10 Nylon-Tipped Dry-Clutch Screw (Local Hardware)",
            "Local / Hardware Store",
            "Needs Manual Pick",
            1,
            1,
            6.50,
            0.0,
            1,
            1,
            "=6.50",
            2,
            1,
            "=6.50",
            4,
            1,
            "=11.00",
            "NEEDS MANUAL PICK",
            "M5x20 cam pivots, M4x10/12 spring anchors, M4x10 nylon-tipped clutch screw, M3x6..20 housing/trigger screws. Also buy M8x35 locally (~C$1/bolt) to replace AE-32.",
            "manual_screws",
        ),
        (
            "LOC-S02",
            "USB-C (Sticks-Only)",
            "Direct USB-C Data Cable per Stick (ONLY needed if running Sticks-Only Wired with NO Dashboard)",
            "Local / Amazon / AE",
            "Needs Manual Pick",
            1,
            1,
            8.00,
            0.0,
            "=F{r}*1",
            "=J{r}",
            "=K{r}*H{r}",
            "=F{r}*2",
            "=M{r}",
            "=N{r}*H{r}",
            "=F{r}*4",
            "=P{r}",
            "=Q{r}*H{r}",
            "STICKS-ONLY WIRED",
            "Excluded when building a Dashboard (Dashboard includes 4x L-CHG/R-CHG bulkheads + hub). Add only for wired Sticks-Only.",
            "manual_usbc",
        ),
    ]
    for mr in manual_rows:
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
            mr[9].format(r=r) if isinstance(mr[9], str) else mr[9],
            mr[10].format(r=r) if isinstance(mr[10], str) else mr[10],
            mr[11].format(r=r) if isinstance(mr[11], str) else mr[11],
            mr[12].format(r=r) if isinstance(mr[12], str) else mr[12],
            mr[13].format(r=r) if isinstance(mr[13], str) else mr[13],
            mr[14].format(r=r) if isinstance(mr[14], str) else mr[14],
            mr[15].format(r=r) if isinstance(mr[15], str) else mr[15],
            mr[16].format(r=r) if isinstance(mr[16], str) else mr[16],
            mr[17].format(r=r) if isinstance(mr[17], str) else mr[17],
            mr[18],
            mr[19],
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = RED_FILL
            c.border = CELL_BORDER
            if col_idx == 19:
                c.font = TAG_RED_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 4, 5):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (6, 7, 10, 11, 13, 14, 16, 17):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (8, 9, 12, 15, 18):
                c.font = BOLD_FONT if col_idx in (12, 15, 18) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        ws.row_dimensions[r].height = 28
        refs[mr[20]] = r
        r += 1

    # Section 6: Optional Wireless 21700 Batteries
    style_section_bar(ws, r, max_col, "SECTION 6 — OPTIONAL WIRELESS STICK BATTERY UPGRADE (Skip for Wired Day-1)")
    r += 1
    bat_start = r
    bat_rows = [
        (
            "OPT-B01",
            "Battery (Optional)",
            "Protected 21700 Li-Ion Cell (3.7V 5000mAh w/ built-in PCM, <=75.0x21.7mm)",
            "Battery Specialist",
            "Local / 18650Canada",
            1,
            1,
            13.00,
            0.0,
        ),
        (
            "OPT-B02",
            "Battery (Optional)",
            "JST-PH 2.0mm 2-Pin Leads (150mm) + Keystone/Nickel Contacts",
            "Local / AE",
            "Verify Red=Pin1(+)",
            1,
            1,
            1.40,
            0.0,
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
            f"=F{r}*1",
            f"=CEILING(J{r}/G{r},1)",
            f"=K{r}*H{r}",
            f"=F{r}*2",
            f"=CEILING(M{r}/G{r},1)",
            f"=N{r}*H{r}",
            f"=F{r}*4",
            f"=CEILING(P{r}/G{r},1)",
            f"=Q{r}*H{r}",
            "OPTIONAL WIRELESS",
            "Skip for Day-1 wired operation; add anytime via rear stick ports.",
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = fill
            c.border = CELL_BORDER
            if col_idx == 19:
                c.font = TAG_MUTED_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 4, 5):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (6, 7, 10, 11, 13, 14, 16, 17):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (8, 9, 12, 15, 18):
                c.font = BOLD_FONT if col_idx in (12, 15, 18) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        ws.row_dimensions[r].height = 24
        r += 1
    bat_end = r - 1
    ws.cell(row=r, column=3, value="Subtotal — Optional Wireless Battery Kit (21700 + JST-PH)").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = SECTION_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    for col_idx in (12, 15, 18):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{bat_start}:{col_let}{bat_end})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[r].height = 22
    refs["bat_sub"] = r
    r += 2

    # Scenario Totals on Sheet 2
    style_section_bar(ws, r, max_col, "JOYSTICKS STANDALONE SCENARIO TOTALS (Incl. AliExpress Stick+Shared + PCBAs + Local Screws + Direct USB-C)")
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
        for col_idx in (12, 15, 18):
            col_let = get_column_letter(col_idx)
            parts = [
                f"{col_let}{refs['ae_stick_sub']}",
                f"{col_let}{refs['ae_shared_sub']}",
                f"{col_let}{refs['pcb_sub']}",
                f"{col_let}{refs[pr_key]}",
                f"{col_let}{refs['manual_screws']}",
                f"{col_let}{refs['manual_usbc']}",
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

    set_col_widths(
        ws,
        {
            1: 10,
            2: 20,
            3: 48,
            4: 18,
            5: 22,
            6: 10,
            7: 10,
            8: 13,
            9: 11,
            10: 8,
            11: 9,
            12: 12,
            13: 8,
            14: 9,
            15: 12,
            16: 8,
            17: 9,
            18: 12,
            19: 24,
            20: 52,
        },
    )
    return refs


def build_dashboard_bom(wb: Workbook, cart_row_map: dict[int, int]) -> dict[str, int]:
    """Build Tab 3: 'Dashboard BOM (1-2 Units)' and return key subtotal row indices."""
    ws = wb.create_sheet("Dashboard BOM (1-2 Units)")
    ws.views.sheetView[0].showGridLines = True
    max_col = 17  # A..Q
    style_banner(
        ws,
        max_col,
        "HEAVYSIM COCKPIT — DASHBOARD BOM (1 OR 2 UNITS)",
        "Uses off-the-shelf ESP32-S3-DevKitC-1 (N16R8) in console_devkit_cradle. AliExpress rows link to 'Shared Bulk & Cart Ref'.",
    )

    headers = [
        "Ref #",
        "Category",
        "Item & Engineering Specification",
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
        "Engineering & Sourcing Notes",
    ]
    hdr_row = 4
    for col_idx, h in enumerate(headers, start=1):
        c = ws.cell(row=hdr_row, column=col_idx, value=h)
        c.font = HEADER_FONT
        c.fill = NAVY_FILL
        c.alignment = ALIGN_CENTER
        c.border = CELL_BORDER
    ws.row_dimensions[hdr_row].height = 28
    ws.freeze_panes = "D5"

    refs: dict[str, int] = {}
    r = 5

    def write_ali_rows(items: list[AliExpressItem], section_label: str, sub_key: str, sub_label: str) -> None:
        nonlocal r
        style_section_bar(ws, r, max_col, section_label)
        r += 1
        sec_start = r
        for idx, item in enumerate(items):
            src = cart_row_map[item.cart_no]
            fill = row_fill_for_highlight(item.highlight, idx)
            vals = [
                f"AE-{item.cart_no:02d}",
                item.category,
                f"='Shared Bulk & Cart Ref'!D{src}",
                f"='Shared Bulk & Cart Ref'!E{src}",
                f'=HYPERLINK("{item.url}", "Open AliExpress")',
                f"='Shared Bulk & Cart Ref'!H{src}",
                f"='Shared Bulk & Cart Ref'!I{src}",
                f"='Shared Bulk & Cart Ref'!J{src}",
                f"='Shared Bulk & Cart Ref'!K{src}",
                f"=F{r}*1",
                f"=CEILING(J{r}/G{r},1)",
                f"=IF(K{r}>0,K{r}*H{r}+I{r},0)",
                f"=F{r}*2",
                f"=CEILING(M{r}/G{r},1)",
                f"=IF(N{r}>0,N{r}*H{r}+I{r},0)",
                item.tag,
                item.notes,
            ]
            for col_idx, v in enumerate(vals, start=1):
                c = ws.cell(row=r, column=col_idx, value=v)
                c.fill = fill
                c.border = CELL_BORDER
                if col_idx == 5:
                    c.font = LINK_FONT
                    c.alignment = ALIGN_CENTER
                elif col_idx == 16:
                    c.font = tag_font_for_highlight(item.highlight)
                    c.alignment = ALIGN_CENTER
                elif col_idx in (1, 4):
                    c.font = BODY_FONT
                    c.alignment = ALIGN_CENTER
                elif col_idx in (6, 7, 10, 11, 13, 14):
                    c.font = BODY_FONT
                    c.alignment = ALIGN_RIGHT
                    c.number_format = INT_FMT
                elif col_idx in (8, 9, 12, 15):
                    c.font = BOLD_FONT if col_idx in (12, 15) else BODY_FONT
                    c.alignment = ALIGN_RIGHT
                    c.number_format = CAD_FMT
                else:
                    c.font = BODY_FONT
                    c.alignment = ALIGN_LEFT
            ws.row_dimensions[r].height = 28
            r += 1
        sec_end = r - 1
        ws.cell(row=r, column=3, value=sub_label).font = BOLD_FONT
        for col_idx in range(1, max_col + 1):
            ws.cell(row=r, column=col_idx).fill = GREEN_FILL
            ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
        for col_idx in (12, 15):
            col_let = get_column_letter(col_idx)
            c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{sec_start}:{col_let}{sec_end})")
            c.font = BOLD_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
        ws.row_dimensions[r].height = 22
        refs[sub_key] = r
        r += 1

    dash_ali = [it for it in ALIEXPRESS_ITEMS if it.scope == "Dashboard"]
    shared_ali = [it for it in ALIEXPRESS_ITEMS if it.scope == "Shared"]

    write_ali_rows(
        dash_ali,
        "SECTION 1 — ALIEXPRESS DASHBOARD-SPECIFIC PARTS (16 Verified Cart Lines)",
        "ae_dash_sub",
        "Subtotal — AliExpress Dashboard-Specific Parts",
    )
    write_ali_rows(
        shared_ali,
        "SECTION 2 — ALIEXPRESS SHARED PARTS (Also Used by Sticks — Deduplicated in Combined Rig Summary)",
        "ae_shared_sub",
        "Subtotal — AliExpress Shared Parts (Standalone Dashboard View)",
    )

    # Section 3: 3D Printing Options (Dashboard)
    style_section_bar(ws, r, max_col, "SECTION 3 — DASHBOARD 3D PRINTING TIERS (Choose 1 Option Below)")
    r += 1
    dprint_rows = [
        (
            "DPRT-OPT1",
            "3D Print (Home FDM)",
            "Option 1: Home ASA / Matte PETG Enclosure, Lid, Faceplates, DevKit Cradle + 0.12mm Knobs",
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
        vals = [
            dr[0],
            dr[1],
            dr[2],
            dr[3],
            dr[4],
            dr[5],
            dr[6],
            dr[7],
            dr[8],
            dr[9],
            dr[10],
            dr[11],
            dr[12],
            dr[13],
            dr[14],
            dr[15],
            dr[16],
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = fill
            c.border = CELL_BORDER
            if col_idx == 16:
                c.font = TAG_AMBER_FONT if idx == 0 else TAG_MUTED_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 4):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (6, 7, 10, 11, 13, 14):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (8, 9, 12, 15):
                c.font = BOLD_FONT if col_idx in (12, 15) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        ws.row_dimensions[r].height = 28
        refs[dr[17]] = r
        r += 1

    # Section 4: Non-AliExpress / Manual Pick (Peach/Red highlight)
    style_section_bar(ws, r, max_col, "SECTION 4 — NON-ALIEXPRESS / LOCAL HARDWARE (Needs Manual Pick)", RED_FILL)
    r += 1
    dman_start = r
    dman_rows = [
        (
            "LOC-D01",
            "Hinges (Manual Pick)",
            "Constant-Torque M5 Friction Hinges (~40x36 mm)",
            "Amazon / McMaster / Specialty",
            "Needs Manual Pick",
            2,
            1,
            8.30,
            0.0,
            "Mounts 2-piece clamshell lid at X=+/-68mm into recessed housing seats w/ 144-deg rear stops.",
        ),
        (
            "LOC-D02",
            "Switches (Manual Pick)",
            "12mm Short Flat-Paddle Toggles (1x ON-OFF + 1x (ON)-OFF-(ON), <=15mm paddle)",
            "DigiKey / Mouser / Local",
            "Needs Manual Pick",
            2,
            1,
            3.80,
            0.0,
            "CRITICAL: <=15mm flat paddle required for >=7.0mm closed-lid touchscreen glass clearance.",
        ),
        (
            "LOC-D03",
            "LED Resistor",
            "220-ohm 1/4W Resistor (for 5V Start Button LED)",
            "Local / Electronics Shop",
            "Needs Manual Pick",
            1,
            1,
            0.10,
            0.0,
            "Current-limiting resistor in series with 19mm Green Start button 5V LED.",
        ),
        (
            "LOC-D04",
            "Fasteners (Local)",
            "Standard M3/M4/M5/M6 Screws (Dashboard hinges, clamp bars, lid, faceplates, desk clamp)",
            "Local / Hardware Store",
            "Needs Manual Pick",
            1,
            1,
            6.00,
            0.0,
            "M5x10-16 hinges, M3/M4 faceplate/clamp/standoff screws, M6 desk clamp thumb screw (10.00 covers 2 dashes).",
        ),
    ]
    for idx, dm in enumerate(dman_rows):
        is_screw = dm[0] == "LOC-D04"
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
            f"=F{r}*1",
            f"=CEILING(J{r}/G{r},1)",
            f"=K{r}*H{r}+I{r}",
            f"=F{r}*2",
            f"=CEILING(M{r}/G{r},1)",
            "=10.00" if is_screw else f"=N{r}*H{r}+I{r}",
            "NEEDS MANUAL PICK",
            dm[9],
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=col_idx, value=v)
            c.fill = RED_FILL
            c.border = CELL_BORDER
            if col_idx == 16:
                c.font = TAG_RED_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (1, 4, 5):
                c.font = BODY_FONT
                c.alignment = ALIGN_CENTER
            elif col_idx in (6, 7, 10, 11, 13, 14):
                c.font = BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = INT_FMT
            elif col_idx in (8, 9, 12, 15):
                c.font = BOLD_FONT if col_idx in (12, 15) else BODY_FONT
                c.alignment = ALIGN_RIGHT
                c.number_format = CAD_FMT
            else:
                c.font = BODY_FONT
                c.alignment = ALIGN_LEFT
        ws.row_dimensions[r].height = 28
        r += 1
    dman_end = r - 1
    ws.cell(row=r, column=3, value="Subtotal — Non-AliExpress / Manual-Pick Dashboard Hardware").font = BOLD_FONT
    for col_idx in range(1, max_col + 1):
        ws.cell(row=r, column=col_idx).fill = RED_FILL
        ws.cell(row=r, column=col_idx).border = TOTAL_BORDER
    for col_idx in (12, 15):
        col_let = get_column_letter(col_idx)
        c = ws.cell(row=r, column=col_idx, value=f"=SUM({col_let}{dman_start}:{col_let}{dman_end})")
        c.font = BOLD_FONT
        c.alignment = ALIGN_RIGHT
        c.number_format = CAD_FMT
    ws.row_dimensions[r].height = 22
    refs["dman_sub"] = r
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
        for col_idx in (12, 15):
            col_let = get_column_letter(col_idx)
            c = ws.cell(
                row=r,
                column=col_idx,
                value=f"={col_let}{refs['ae_dash_sub']}+{col_let}{refs['ae_shared_sub']}+{col_let}{refs[pr_key]}+{col_let}{refs['dman_sub']}",
            )
            c.font = BOLD_FONT
            c.alignment = ALIGN_RIGHT
            c.number_format = CAD_FMT
        ws.row_dimensions[r].height = 22
        refs[out_key] = r
        r += 1

    set_col_widths(
        ws,
        {
            1: 10,
            2: 20,
            3: 48,
            4: 20,
            5: 22,
            6: 10,
            7: 10,
            8: 13,
            9: 11,
            10: 8,
            11: 9,
            12: 12,
            13: 8,
            14: 9,
            15: 12,
            16: 22,
            17: 52,
        },
    )
    return refs


def build_summary_tab(
    wb: Workbook,
    stick_refs: dict[str, int],
    dash_refs: dict[str, int],
) -> None:
    """Build Tab 1: 'Summary & Scenarios' and move it to index 0."""
    ws = wb.create_sheet("Summary & Scenarios", 0)
    ws.views.sheetView[0].showGridLines = True
    max_col = 8  # A..H
    style_banner(
        ws,
        max_col,
        "HEAVYSIM COCKPIT V1 — MULTI-RIG BOM & COST SCENARIO WORKBOOK (CAD, DEC 2026)",
        "100% Formula-Driven Executive Summary across 1 / 2 / 4 Sticks & 1 / 2 Dashboards. Zero double-counting on shared hardware.",
    )

    # Legend
    r = 4
    style_section_bar(ws, r, max_col, "COLOR LEGEND & WORKBOOK GUIDE")
    r += 1
    legend_rows = [
        ("Amber / Gold (#FFF3CD)", "Shared / Bulk Pack Savings — 1 pack covers multiple Sticks, multiple Dashboards, or BOTH Sticks + Dash.", AMBER_FILL, TAG_AMBER_FONT),
        ("Blue (#EBF5FF)", "Flagged Kit / Overpriced vs Local — M8x35 (cheaper local) + 400pc Brass Inserts & 150pc Nylocs (also Shared Sticks+Dash).", BLUE_FILL, TAG_BLUE_FONT),
        ("Peach / Red (#FDE8E8)", "Needs Manual Pick (Non-AliExpress) — M5 Friction Hinges, 12mm Flat-Paddle Toggles, Standard Screws, 220-ohm Resistor.", RED_FILL, TAG_RED_FONT),
        ("Green (#E8F5E9)", "Formula-Verified Subtotals & Scenario Totals — Linked live across all 4 tabs.", GREEN_FILL, BOLD_FONT),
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

    # Rows 44, 45, 46, 43 on 'Shared Bulk & Cart Ref'
    cart_sheet = "'Shared Bulk & Cart Ref'"
    t1_rows = [
        ("Stick-Only AliExpress Lines (18 lines)", 44, ZEBRA_FILL, BODY_FONT),
        ("Dashboard-Only AliExpress Lines (16 lines)", 45, WHITE_FILL, BODY_FONT),
        ("Shared Sticks + Dashboard Lines (4 lines)", 46, AMBER_FILL, BOLD_FONT),
        ("TOTAL ALIEXPRESS CART (All 38 Lines, Deduplicated)", 43, GREEN_FILL, BOLD_FONT),
    ]
    ae_total_row = r + 3
    for idx, (lbl, src_r, fill, font) in enumerate(t1_rows):
        c0 = ws.cell(row=r, column=1, value=lbl)
        c0.font = font
        c0.fill = fill
        c0.alignment = ALIGN_LEFT
        c0.border = TOTAL_BORDER if idx == 3 else CELL_BORDER
        col_map = [
            (2, "R"),  # 1S
            (3, "S"),  # 2S
            (4, "T"),  # 4S
            (5, "U"),  # 1D
            (6, "V"),  # 2D
            (7, "N"),  # 1 Rig
            (8, "Q"),  # 2 Rigs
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

    # Shared deduplication savings line
    ws.cell(row=r, column=1, value="Savings from Sharing 4 Hardware Lines Across Sticks + Dash").font = TAG_AMBER_FONT
    ws.cell(row=r, column=1).fill = AMBER_FILL
    ws.cell(row=r, column=1).border = CELL_BORDER
    for col_idx in range(2, 7):
        ws.cell(row=r, column=col_idx, value="—").alignment = ALIGN_CENTER
        ws.cell(row=r, column=col_idx).fill = AMBER_FILL
        ws.cell(row=r, column=col_idx).border = CELL_BORDER
    # 1 Rig savings: (2S shared + 1D shared) - 1R shared
    c_1r_sav = ws.cell(row=r, column=7, value=f"=C{ae_total_row-1}+E{ae_total_row-1}-G{ae_total_row-1}")
    c_1r_sav.font = TAG_AMBER_FONT
    c_1r_sav.fill = AMBER_FILL
    c_1r_sav.alignment = ALIGN_RIGHT
    c_1r_sav.number_format = CAD_FMT
    c_1r_sav.border = CELL_BORDER
    # 2 Rigs savings: (4S shared + 2D shared) - 2R shared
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

    # Build combined 1-Rig (G) and 2-Rig (H) formulas cleanly without double-counting shared AliExpress or sticks-only USB-C!
    def rig_formula(stick_col: str, dash_col: str, rig_ae_col: str, spr_key: str, dpr_key: str, has_bat: bool) -> str:
        parts = [
            f"{cart_sheet}!{rig_ae_col}43",  # Deduplicated 38-line AliExpress cart
            f"{jb}!{stick_col}{stick_refs['pcb_sub']}",
            f"{jb}!{stick_col}{stick_refs[spr_key]}",
            f"{jb}!{stick_col}{stick_refs['manual_screws']}",
            f"{db}!{dash_col}{dash_refs[dpr_key]}",
            f"{db}!{dash_col}{dash_refs['dman_sub']}",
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

    for s_label, s_tot_key, d_tot_key, spr_key, dpr_key, has_bat, fill in scenarios:
        c0 = ws.cell(row=r, column=1, value=s_label)
        c0.font = BOLD_FONT if fill in (AMBER_FILL, GREEN_FILL) else BODY_FONT
        c0.fill = fill
        c0.alignment = ALIGN_LEFT
        c0.border = CELL_BORDER
        row_formulas = {
            2: f"={jb}!L{stick_refs[s_tot_key]}",
            3: f"={jb}!O{stick_refs[s_tot_key]}",
            4: f"={jb}!R{stick_refs[s_tot_key]}",
            5: f"={db}!L{dash_refs[d_tot_key]}",
            6: f"={db}!O{dash_refs[d_tot_key]}",
            7: rig_formula("O", "L", "N", spr_key, dpr_key, has_bat),
            8: rig_formula("R", "O", "Q", spr_key, dpr_key, has_bat),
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
        ("AliExpress Cart (All 38 Lines, Deduplicated)", f"={cart_sheet}!N43", f"={cart_sheet}!Q43", "Includes DevKitC-1, Waveshare 7in, hub, bearings, N52 magnets, MT6701 ICs, console controls, shared fasteners.", WHITE_FILL),
        ("JLCPCB Stick PCBAs (main_ctrl + grip_ctrl + pod minus U1)", f"={jb}!O{stick_refs['pcb_sub']}", f"={jb}!R{stick_refs['pcb_sub']}", "1 Rig uses 2-pc batches + 10 pods; 2 Rigs uses 5-pc batches + 20 pods (incl. 1 spare controller/grip + 4 pods).", AMBER_FILL),
        ("3D Printing (Zero-SLS Home Print PA-CF/PETG-CF + ASA)", f"={jb}!O{stick_refs['print_home']}+{db}!L{dash_refs['dprint_home']}", f"={jb}!R{stick_refs['print_home']}+{db}!O{dash_refs['dprint_home']}", "~C$20/stick @ 2S, ~C$17/stick @ 4S + ~C$20/dash. Add Smart Minimal SLS or Full SLS+SLA delta from Table 2.", ZEBRA_FILL),
        ("Local / Manual-Pick Hardware (Hinges, Flat Toggles, Screws, 220R)", f"={jb}!O{stick_refs['manual_screws']}+{db}!L{dash_refs['dman_sub']}", f"={jb}!R{stick_refs['manual_screws']}+{db}!O{dash_refs['dman_sub']}", "M5 constant-torque friction hinges, <=15mm flat-paddle toggles, local M3-M6 screws, 220-ohm LED resistor.", RED_FILL),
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
    ws.cell(row=r, column=1, value="+ Optional Wireless Kit (Protected 21700 Cells + JST-PH Leads)").font = BODY_FONT
    ws.cell(row=r, column=1).fill = WHITE_FILL
    ws.cell(row=r, column=1).border = CELL_BORDER
    for col_idx, f_str in ((2, f"={jb}!O{stick_refs['bat_sub']}"), (3, f"={jb}!R{stick_refs['bat_sub']}")):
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

    set_col_widths(
        ws,
        {
            1: 54,
            2: 14,
            3: 14,
            4: 14,
            5: 14,
            6: 14,
            7: 16,
            8: 16,
        },
    )


def main() -> None:
    wb = Workbook()
    # Remove default sheet after building named sheets
    default_ws = wb.active

    cart_row_map = build_shared_bulk_cart_ref(wb)
    stick_refs = build_joysticks_bom(wb, cart_row_map)
    dash_refs = build_dashboard_bom(wb, cart_row_map)
    build_summary_tab(wb, stick_refs, dash_refs)

    wb.remove(default_ws)
    # Tab order: Summary & Scenarios, Joysticks BOM (1-2-4 Sticks), Dashboard BOM (1-2 Units), Shared Bulk & Cart Ref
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
