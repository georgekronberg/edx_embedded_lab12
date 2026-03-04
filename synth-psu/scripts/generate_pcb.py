#!/usr/bin/env python3
"""
Generate KiCad 7 PCB layout (.kicad_pcb) for the Synth PSU ±12V/3A.

Produces a 2-layer PCB (80mm × 60mm) with:
  - All component footprints placed
  - Power and signal traces routed
  - Ground pour on the back copper layer
  - Board outline with rounded corners
  - Silkscreen labels

Written as raw KiCad S-expression text.
"""

import uuid
import os
import math

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), '..', 'kicad', 'synth-psu.kicad_pcb')

# Board dimensions (mm)
BOARD_W = 80.0
BOARD_H = 60.0
CORNER_R = 1.0

def uid():
    return str(uuid.uuid4())

# ──────────────────────────────────────────────────────────────
# Net definitions
# ──────────────────────────────────────────────────────────────
NETS = {
    0: "",           # unconnected
    1: "GND",
    2: "+20V",
    3: "+12V_RAW",
    4: "-12V_RAW",
    5: "+12V",
    6: "-12V",
    7: "VBUS_RAW",
    8: "VBUS",
    9: "CC1",
    10: "CC2",
    11: "SW1",
    12: "SW2",
    13: "FB1_MID",
    14: "FB2_MID",
    15: "EN1_MID",
    16: "EN2_MID",
    17: "COMP1",
    18: "COMP2",
    19: "BOOT1",
    20: "BOOT2",
    21: "PG",
    22: "VDD_CH224K",
}

def net_defs():
    lines = []
    for nid, name in NETS.items():
        lines.append(f'  (net {nid} "{name}")')
    return "\n".join(lines)


# ──────────────────────────────────────────────────────────────
# Footprint generators
# ──────────────────────────────────────────────────────────────
def pad_smd(num, shape, x, y, w, h, layers, net_id, net_name, rotation=0):
    return f"""    (pad "{num}" smd {shape} (at {x} {y} {rotation}) (size {w} {h})
      (layers {layers})
      (net {net_id} "{net_name}")
      (uuid "{uid()}")
    )"""

def pad_thru(num, shape, x, y, pad_w, pad_h, drill, layers, net_id, net_name):
    return f"""    (pad "{num}" thru_hole {shape} (at {x} {y}) (size {pad_w} {pad_h}) (drill {drill})
      (layers {layers})
      (net {net_id} "{net_name}")
      (uuid "{uid()}")
    )"""

def fp_text(ttype, text, x, y, layer="F.SilkS", size=1.0):
    return f"""    (fp_text {ttype} "{text}" (at {x} {y}) (layer "{layer}")
      (effects (font (size {size} {size}) (thickness 0.15)))
      (uuid "{uid()}")
    )"""

def fp_line(x1, y1, x2, y2, layer="F.SilkS", width=0.12):
    return f"""    (fp_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width {width}) (type solid)) (layer "{layer}") (uuid "{uid()}")
    )"""

def fp_rect(x1, y1, x2, y2, layer="F.SilkS", width=0.12):
    return f"""    (fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width {width}) (type solid)) (fill none) (layer "{layer}") (uuid "{uid()}")
    )"""

def fp_circle(cx, cy, r, layer="F.SilkS", width=0.12):
    ex = cx + r
    ey = cy
    return f"""    (fp_circle (center {cx} {cy}) (end {ex} {ey}) (stroke (width {width}) (type solid)) (fill none) (layer "{layer}") (uuid "{uid()}")
    )"""


def footprint_0805(ref, value, x, y, rot, net1_id, net1_name, net2_id, net2_name):
    """Generic 0805 2-pad SMD footprint (resistors, caps, LEDs)."""
    return f"""  (footprint "Resistor_SMD:R_0805_2012Metric" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "{value}")
    {fp_text("reference", ref, 0, -1.5, "F.SilkS", 0.8)}
    {fp_text("value", value, 0, 1.5, "F.Fab", 0.8)}
    {fp_rect(-1.1, -0.65, 1.1, 0.65, "F.SilkS", 0.12)}
    {pad_smd("1", "roundrect", -0.95, 0, 0.7, 1.0, '"F.Cu" "F.Paste" "F.Mask"', net1_id, net1_name)}
    {pad_smd("2", "roundrect", 0.95, 0, 0.7, 1.0, '"F.Cu" "F.Paste" "F.Mask"', net2_id, net2_name)}
  )
"""

def footprint_1210(ref, value, x, y, rot, net1_id, net1_name, net2_id, net2_name):
    """1210 capacitor footprint."""
    return f"""  (footprint "Capacitor_SMD:C_1210_3225Metric" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "{value}")
    {fp_text("reference", ref, 0, -2.0, "F.SilkS", 0.8)}
    {fp_text("value", value, 0, 2.0, "F.Fab", 0.8)}
    {fp_rect(-1.8, -1.35, 1.8, 1.35, "F.SilkS", 0.12)}
    {pad_smd("1", "roundrect", -1.4, 0, 1.2, 2.2, '"F.Cu" "F.Paste" "F.Mask"', net1_id, net1_name)}
    {pad_smd("2", "roundrect", 1.4, 0, 1.2, 2.2, '"F.Cu" "F.Paste" "F.Mask"', net2_id, net2_name)}
  )
"""

def footprint_electrolytic_8mm(ref, value, x, y, rot, net_pos_id, net_pos, net_neg_id, net_neg):
    """8mm radial electrolytic capacitor (SMD or through-hole)."""
    return f"""  (footprint "Capacitor_SMD:CP_Elec_8x10.5" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "{value}")
    {fp_text("reference", ref, 0, -5.5, "F.SilkS", 0.8)}
    {fp_text("value", value, 0, 5.5, "F.Fab", 0.8)}
    {fp_circle(0, 0, 4.5, "F.SilkS", 0.12)}
    {fp_line(-4.5, -1.0, -4.5, 1.0, "F.SilkS", 0.25)}
    {pad_smd("1", "roundrect", -3.0, 0, 2.0, 2.5, '"F.Cu" "F.Paste" "F.Mask"', net_pos_id, net_pos)}
    {pad_smd("2", "roundrect", 3.0, 0, 2.0, 2.5, '"F.Cu" "F.Paste" "F.Mask"', net_neg_id, net_neg)}
  )
"""

def footprint_inductor_12mm(ref, value, x, y, rot, net1_id, net1_name, net2_id, net2_name):
    """12.5mm shielded power inductor (e.g., Bourns SRR1260)."""
    return f"""  (footprint "Inductor_SMD:L_12x12mm_H8mm" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "{value}")
    {fp_text("reference", ref, 0, -7.5, "F.SilkS", 1.0)}
    {fp_text("value", value, 0, 7.5, "F.Fab", 1.0)}
    {fp_rect(-6.35, -6.35, 6.35, 6.35, "F.SilkS", 0.15)}
    {fp_circle(-5.5, -5.5, 0.3, "F.SilkS", 0.3)}
    {pad_smd("1", "rect", -4.5, 0, 3.5, 5.0, '"F.Cu" "F.Paste" "F.Mask"', net1_id, net1_name)}
    {pad_smd("2", "rect", 4.5, 0, 3.5, 5.0, '"F.Cu" "F.Paste" "F.Mask"', net2_id, net2_name)}
  )
"""

def footprint_soic8_powerpad(ref, value, x, y, rot, pin_nets):
    """SOIC-8 with exposed/thermal pad (TPS54560DDA).
    pin_nets: dict {pin_number: (net_id, net_name)} for pins 1-9 (9=exposed pad)"""
    pads = []
    # SOIC-8 pin positions: pins 1-4 on left, pins 5-8 on right, 1.27mm pitch
    pin_x = {1: -2.7, 2: -2.7, 3: -2.7, 4: -2.7,
             5: 2.7,  6: 2.7,  7: 2.7,  8: 2.7}
    pin_y = {1: -1.905, 2: -0.635, 3: 0.635, 4: 1.905,
             5: 1.905,  6: 0.635,  7: -0.635, 8: -1.905}

    for p in range(1, 9):
        nid, nname = pin_nets.get(p, (0, ""))
        pads.append(pad_smd(str(p), "rect", pin_x[p], pin_y[p], 1.5, 0.6,
                           '"F.Cu" "F.Paste" "F.Mask"', nid, nname))

    # Exposed thermal pad (pin 9)
    nid, nname = pin_nets.get(9, (0, ""))
    pads.append(pad_smd("9", "rect", 0, 0, 3.5, 3.5,
                        '"F.Cu" "F.Paste" "F.Mask"', nid, nname))

    pads_str = "\n".join(pads)
    return f"""  (footprint "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "{value}")
    {fp_text("reference", ref, 0, -3.5, "F.SilkS", 0.8)}
    {fp_text("value", value, 0, 3.5, "F.Fab", 0.8)}
    {fp_rect(-2.45, -2.95, 2.45, 2.95, "F.SilkS", 0.12)}
    {fp_circle(-2.0, -2.5, 0.2, "F.SilkS", 0.2)}
    {pads_str}
  )
"""

def footprint_essop10(ref, value, x, y, rot, pin_nets):
    """ESSOP-10 / SOP-10 for CH224K. pin_nets: {pin: (net_id, net_name)}"""
    pads = []
    # ESSOP-10: 5 pins each side, 0.5mm pitch (pins 1-5 left, 6-10 right)
    for i in range(5):
        p = i + 1
        py = -1.0 + i * 0.5
        nid, nname = pin_nets.get(p, (0, ""))
        pads.append(pad_smd(str(p), "rect", -2.2, py, 1.2, 0.3,
                           '"F.Cu" "F.Paste" "F.Mask"', nid, nname))
    for i in range(5):
        p = 10 - i
        py = -1.0 + i * 0.5
        nid, nname = pin_nets.get(p, (0, ""))
        pads.append(pad_smd(str(p), "rect", 2.2, py, 1.2, 0.3,
                           '"F.Cu" "F.Paste" "F.Mask"', nid, nname))
    # Exposed pad
    nid, nname = pin_nets.get(0, (1, "GND"))
    pads.append(pad_smd("EP", "rect", 0, 0, 2.0, 2.0,
                        '"F.Cu" "F.Paste" "F.Mask"', nid, nname))

    pads_str = "\n".join(pads)
    return f"""  (footprint "Package_SO:ESSOP-10_3x3mm_P0.5mm" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "{value}")
    {fp_text("reference", ref, 0, -2.5, "F.SilkS", 0.6)}
    {fp_text("value", value, 0, 2.5, "F.Fab", 0.6)}
    {fp_rect(-1.75, -1.75, 1.75, 1.75, "F.SilkS", 0.1)}
    {fp_circle(-1.5, -1.5, 0.15, "F.SilkS", 0.15)}
    {pads_str}
  )
"""

def footprint_usb_c_16pin(ref, x, y, rot):
    """USB-C 16-pin SMD receptacle (simplified footprint)."""
    pads = []
    # Simplified: VBUS (A4,B4), GND (A1,B1,A12,B12), CC1 (A5), CC2 (B5)
    # SMD pads on two rows
    pin_map = {
        "A1": (1, "GND"), "A4": (8, "VBUS"), "A5": (9, "CC1"),
        "B5": (10, "CC2"), "B1": (1, "GND"),
        "A9": (8, "VBUS"), "A12": (1, "GND"), "B12": (1, "GND"),
    }
    # Two rows of 6 pads, 0.5mm pitch, plus shield tabs
    row_pins_top = ["A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12"]
    row_pins_bot = ["B12", "B9", "B8", "B7", "B6", "B5", "B4", "B1"]

    for i, pname in enumerate(row_pins_top):
        px = -2.8 + i * 0.8
        nid, nname = 0, ""
        if pname in pin_map:
            nid, nname = pin_map[pname][0], NETS[pin_map[pname][0]]
        pads.append(pad_smd(pname, "rect", px, -4.0, 0.5, 1.0,
                           '"F.Cu" "F.Paste" "F.Mask"', nid, nname))

    for i, pname in enumerate(row_pins_bot):
        px = -2.8 + i * 0.8
        nid, nname = 0, ""
        if pname in pin_map:
            nid, nname = pin_map[pname][0], NETS[pin_map[pname][0]]
        pads.append(pad_smd(pname, "rect", px, 4.0, 0.5, 1.0,
                           '"F.Cu" "F.Paste" "F.Mask"', nid, nname))

    # Shield / anchor through-hole pads
    pads.append(pad_thru("S1", "oval", -4.32, 0, 1.5, 1.0, 0.7,
                         '"*.Cu" "*.Mask"', 1, "GND"))
    pads.append(pad_thru("S2", "oval", 4.32, 0, 1.5, 1.0, 0.7,
                         '"*.Cu" "*.Mask"', 1, "GND"))

    pads_str = "\n".join(pads)
    return f"""  (footprint "Connector_USB:USB_C_Receptacle_GCT_USB4125" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "USB-C")
    {fp_text("reference", ref, 0, -7, "F.SilkS", 1.0)}
    {fp_text("value", "USB-C", 0, 7, "F.Fab", 1.0)}
    {fp_rect(-4.47, -4.47, 4.47, 4.47, "F.SilkS", 0.12)}
    {pads_str}
  )
"""

def footprint_smb_diode(ref, value, x, y, rot, net_a_id, net_a, net_k_id, net_k):
    """SMB diode footprint (TVS diode)."""
    return f"""  (footprint "Diode_SMD:D_SMB" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "{value}")
    {fp_text("reference", ref, 0, -2.5, "F.SilkS", 0.8)}
    {fp_text("value", value, 0, 2.5, "F.Fab", 0.8)}
    {fp_rect(-2.75, -1.75, 2.75, 1.75, "F.SilkS", 0.12)}
    {fp_line(-2.75, -1.75, -2.75, 1.75, "F.SilkS", 0.25)}
    {pad_smd("1", "rect", -2.0, 0, 1.8, 2.2, '"F.Cu" "F.Paste" "F.Mask"', net_a_id, net_a)}
    {pad_smd("2", "rect", 2.0, 0, 1.8, 2.2, '"F.Cu" "F.Paste" "F.Mask"', net_k_id, net_k)}
  )
"""

def footprint_1812_fuse(ref, value, x, y, rot, net1_id, net1, net2_id, net2):
    """1812 polyfuse footprint."""
    return f"""  (footprint "Fuse:Fuse_1812_4532Metric" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "{value}")
    {fp_text("reference", ref, 0, -2.0, "F.SilkS", 0.8)}
    {fp_text("value", value, 0, 2.0, "F.Fab", 0.8)}
    {fp_rect(-2.5, -1.75, 2.5, 1.75, "F.SilkS", 0.12)}
    {pad_smd("1", "roundrect", -1.9, 0, 1.4, 2.8, '"F.Cu" "F.Paste" "F.Mask"', net1_id, net1)}
    {pad_smd("2", "roundrect", 1.9, 0, 1.4, 2.8, '"F.Cu" "F.Paste" "F.Mask"', net2_id, net2)}
  )
"""

def footprint_pin_header_2x5(ref, x, y, rot, pin_nets):
    """2×5 pin header (2.54mm pitch), through-hole."""
    pads = []
    for row in range(5):
        for col in range(2):
            pnum = row * 2 + col + 1
            px = col * 2.54
            py = row * 2.54
            nid, nname = pin_nets.get(pnum, (0, ""))
            pads.append(pad_thru(str(pnum), "oval" if pnum > 1 else "rect",
                                px, py, 1.7, 1.7, 1.0,
                                '"*.Cu" "*.Mask"', nid, nname))
    pads_str = "\n".join(pads)
    return f"""  (footprint "Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "2x5_Header")
    {fp_text("reference", ref, 1.27, -2.5, "F.SilkS", 1.0)}
    {fp_text("value", "2x5_Header", 1.27, 13, "F.Fab", 1.0)}
    {fp_rect(-1.35, -1.35, 3.89, 11.49, "F.SilkS", 0.12)}
    {pads_str}
  )
"""

def footprint_screw_terminal_3pos(ref, x, y, rot, pin_nets):
    """3-position screw terminal block (5.08mm pitch)."""
    pads = []
    for i in range(3):
        pnum = i + 1
        px = i * 5.08
        nid, nname = pin_nets.get(pnum, (0, ""))
        pads.append(pad_thru(str(pnum), "circle", px, 0, 2.5, 2.5, 1.3,
                            '"*.Cu" "*.Mask"', nid, nname))
    pads_str = "\n".join(pads)
    return f"""  (footprint "TerminalBlock:TerminalBlock_bornier-3_P5.08mm" (layer "F.Cu") (uuid "{uid()}")
    (at {x} {y} {rot})
    (property "Reference" "{ref}")
    (property "Value" "ScrewTerm_3pos")
    {fp_text("reference", ref, 5.08, -3, "F.SilkS", 1.0)}
    {fp_text("value", "ScrewTerm_3pos", 5.08, 3, "F.Fab", 1.0)}
    {fp_rect(-2.54, -2.54, 12.7, 2.54, "F.SilkS", 0.12)}
    {pads_str}
  )
"""


# ──────────────────────────────────────────────────────────────
# Trace / via / graphic helpers
# ──────────────────────────────────────────────────────────────
def trace(x1, y1, x2, y2, width, layer, net_id):
    return f"""  (segment (start {x1} {y1}) (end {x2} {y2}) (width {width}) (layer "{layer}") (net {net_id}) (uuid "{uid()}")
  )"""

def via(x, y, drill, size, net_id):
    return f"""  (via (at {x} {y}) (size {size}) (drill {drill}) (layers "F.Cu" "B.Cu") (net {net_id}) (uuid "{uid()}")
  )"""

def gr_line(x1, y1, x2, y2, layer, width=0.12):
    return f"""  (gr_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width {width}) (type solid)) (layer "{layer}") (uuid "{uid()}")
  )"""

def gr_arc(start_x, start_y, mid_x, mid_y, end_x, end_y, layer, width=0.12):
    return f"""  (gr_arc (start {start_x} {start_y}) (mid {mid_x} {mid_y}) (end {end_x} {end_y}) (stroke (width {width}) (type solid)) (layer "{layer}") (uuid "{uid()}")
  )"""

def gr_text(text, x, y, layer="F.SilkS", size=1.5):
    return f"""  (gr_text "{text}" (at {x} {y}) (layer "{layer}")
    (effects (font (size {size} {size}) (thickness 0.15)))
    (uuid "{uid()}")
  )"""


# ──────────────────────────────────────────────────────────────
# Board outline
# ──────────────────────────────────────────────────────────────
def board_outline():
    r = CORNER_R
    w = BOARD_W
    h = BOARD_H
    lines = []
    # Bottom edge (left to right)
    lines.append(gr_line(r, 0, w-r, 0, "Edge.Cuts", 0.05))
    # Right edge (bottom to top)
    lines.append(gr_line(w, r, w, h-r, "Edge.Cuts", 0.05))
    # Top edge (right to left)
    lines.append(gr_line(w-r, h, r, h, "Edge.Cuts", 0.05))
    # Left edge (top to bottom)
    lines.append(gr_line(0, h-r, 0, r, "Edge.Cuts", 0.05))
    # Corner arcs (bottom-left, bottom-right, top-right, top-left)
    # BL
    mx = r - r*math.cos(math.pi/4)
    my = r - r*math.sin(math.pi/4)
    lines.append(gr_arc(0, r, mx, my, r, 0, "Edge.Cuts", 0.05))
    # BR
    mx = w - r + r*math.cos(math.pi/4)
    my = r - r*math.sin(math.pi/4)
    lines.append(gr_arc(w-r, 0, mx, my, w, r, "Edge.Cuts", 0.05))
    # TR
    mx = w - r + r*math.cos(math.pi/4)
    my = h - r + r*math.sin(math.pi/4)
    lines.append(gr_arc(w, h-r, mx, my, w-r, h, "Edge.Cuts", 0.05))
    # TL
    mx = r - r*math.cos(math.pi/4)
    my = h - r + r*math.sin(math.pi/4)
    lines.append(gr_arc(r, h, mx, my, 0, h-r, "Edge.Cuts", 0.05))
    return "\n".join(lines)


# ──────────────────────────────────────────────────────────────
# Ground pour zone (bottom copper)
# ──────────────────────────────────────────────────────────────
def ground_zone():
    return f"""  (zone (net 1) (net_name "GND") (layer "B.Cu") (uuid "{uid()}")
    (hatch edge 0.5)
    (connect_pads (clearance 0.3))
    (min_thickness 0.25)
    (filled_areas_thickness no)
    (fill yes (thermal_gap 0.5) (thermal_bridge_width 0.5))
    (polygon (pts
      (xy 0.5 0.5) (xy {BOARD_W-0.5} 0.5) (xy {BOARD_W-0.5} {BOARD_H-0.5}) (xy 0.5 {BOARD_H-0.5})
    ))
  )"""


# ──────────────────────────────────────────────────────────────
# Build the full PCB
# ──────────────────────────────────────────────────────────────
def build_pcb():
    footprints = []
    traces_list = []
    vias_list = []
    graphics = []

    # ── Board outline ──
    graphics.append(board_outline())

    # ── Silkscreen labels ──
    graphics.append(gr_text("SYNTH PSU ±12V/3A", 40, 3.5, "F.SilkS", 2.0))
    graphics.append(gr_text("USB-C PD Input", 5, 8, "F.SilkS", 1.0))
    graphics.append(gr_text("+12V", 55, 3.5, "F.SilkS", 1.5))
    graphics.append(gr_text("-12V", 55, 56.5, "F.SilkS", 1.5))
    graphics.append(gr_text("GND", 40, 56.5, "F.SilkS", 1.0))
    graphics.append(gr_text("Rev 1.0", 70, 56.5, "F.SilkS", 0.8))

    # ============================================================
    # Component placement
    # ============================================================
    # All coordinates in mm from board origin (bottom-left = 0,0)
    # KiCad uses top-left origin, so Y increases downward in the file.
    # We'll use (0,0) as top-left corner.

    # ── USB-C connector J1 (left edge, centered vertically) ──
    footprints.append(footprint_usb_c_16pin("J1", 5, 30, 90))

    # ── Polyfuse F1 ──
    footprints.append(footprint_1812_fuse("F1", "5A", 14, 26, 0,
                                          7, "VBUS_RAW", 8, "VBUS"))

    # ── TVS diode D1 ──
    footprints.append(footprint_smb_diode("D1", "SMBJ24A", 14, 32, 90,
                                          8, "VBUS", 1, "GND"))

    # ── Input caps C1 (ceramic), C2 (electrolytic) ──
    footprints.append(footprint_1210("C1", "10u/25V", 20, 26, 0,
                                     8, "VBUS", 1, "GND"))
    footprints.append(footprint_electrolytic_8mm("C2", "100u/25V", 20, 34, 0,
                                                  8, "VBUS", 1, "GND"))

    # ── CH224K U1 ──
    # CH224K pinout mapping for our ESSOP-10 footprint:
    # Pin 1=CFG3, 2=VOUT, 3=CFG2, 4=GND, 5=CFG1, 6=CC2, 7=CC1, 8=VIN, 9=VDD, 10=PG
    ch_nets = {
        1: (2, "+20V"),     # CFG3 → +20V (via 0R)
        2: (2, "+20V"),     # VOUT
        3: (2, "+20V"),     # CFG2 → +20V (via 0R)
        4: (1, "GND"),      # GND
        5: (2, "+20V"),     # CFG1 → +20V (via 0R)
        6: (10, "CC2"),     # CC2
        7: (9, "CC1"),      # CC1
        8: (8, "VBUS"),     # VIN
        9: (22, "VDD_CH224K"), # VDD
        10: (21, "PG"),     # PG
        0: (1, "GND"),      # Exposed pad
    }
    footprints.append(footprint_essop10("U1", "CH224K", 28, 30, 0, ch_nets))

    # ── CH224K decoupling C3, C4 ──
    footprints.append(footprint_0805("C3", "1u", 28, 24, 0,
                                     22, "VDD_CH224K", 1, "GND"))
    footprints.append(footprint_0805("C4", "100n", 28, 22, 0,
                                     22, "VDD_CH224K", 1, "GND"))

    # ── CC pull-downs R4, R5 ──
    footprints.append(footprint_0805("R4", "5.1k", 24, 36, 90,
                                     9, "CC1", 1, "GND"))
    footprints.append(footprint_0805("R5", "5.1k", 26, 36, 90,
                                     10, "CC2", 1, "GND"))

    # ── CFG resistors R1-R3 (0R bridges to +20V) ──
    footprints.append(footprint_0805("R1", "0R", 33, 26, 0,
                                     2, "+20V", 2, "+20V"))
    footprints.append(footprint_0805("R2", "0R", 33, 28, 0,
                                     2, "+20V", 2, "+20V"))
    footprints.append(footprint_0805("R3", "0R", 33, 30, 0,
                                     2, "+20V", 2, "+20V"))

    # ============================================================
    # +12V Buck Converter Section (upper-right area)
    # ============================================================
    # U2 — TPS54560
    u2_x, u2_y = 48, 18
    u2_nets = {
        1: (2, "+20V"),       # VIN
        2: (19, "BOOT1"),     # BOOT
        3: (11, "SW1"),       # SW
        4: (15, "EN1_MID"),   # EN
        5: (0, ""),           # RT/CLK (connected via trace to R10)
        6: (0, ""),           # SS/TR
        7: (17, "COMP1"),     # COMP
        8: (13, "FB1_MID"),   # FB
        9: (1, "GND"),        # GND (exposed pad)
    }
    footprints.append(footprint_soic8_powerpad("U2", "TPS54560", u2_x, u2_y, 0, u2_nets))

    # Input caps for U2: C5, C6
    footprints.append(footprint_1210("C5", "10u/50V", 42, 12, 0,
                                     2, "+20V", 1, "GND"))
    footprints.append(footprint_1210("C6", "10u/50V", 42, 16, 0,
                                     2, "+20V", 1, "GND"))

    # BOOT cap C10
    footprints.append(footprint_0805("C10", "10n", 54, 14, 0,
                                     19, "BOOT1", 11, "SW1"))

    # L1 inductor (SW → +12V_RAW)
    footprints.append(footprint_inductor_12mm("L1", "15uH", 62, 18, 0,
                                               11, "SW1", 3, "+12V_RAW"))

    # Output caps C7, C8, C9
    footprints.append(footprint_electrolytic_8mm("C7", "100u/25V", 72, 12, 0,
                                                  3, "+12V_RAW", 1, "GND"))
    footprints.append(footprint_1210("C8", "22u/25V", 72, 20, 0,
                                     3, "+12V_RAW", 1, "GND"))
    footprints.append(footprint_0805("C9", "100n", 72, 24, 0,
                                     3, "+12V_RAW", 1, "GND"))

    # FB divider: R6 (top, +12V_RAW to FB), R7 (bottom, FB to GND)
    footprints.append(footprint_0805("R6", "100k", 56, 22, 90,
                                     3, "+12V_RAW", 13, "FB1_MID"))
    footprints.append(footprint_0805("R7", "7.15k", 56, 26, 90,
                                     13, "FB1_MID", 1, "GND"))

    # EN divider: R8 (top, +20V to EN), R9 (bottom, EN to GND)
    footprints.append(footprint_0805("R8", "100k", 40, 20, 90,
                                     2, "+20V", 15, "EN1_MID"))
    footprints.append(footprint_0805("R9", "24.9k", 40, 24, 90,
                                     15, "EN1_MID", 1, "GND"))

    # RT/CLK: R10 to GND
    footprints.append(footprint_0805("R10", "51.1k", 38, 18, 90,
                                     0, "", 1, "GND"))

    # SS/TR: C11 to GND
    footprints.append(footprint_0805("C11", "1n", 38, 14, 90,
                                     0, "", 1, "GND"))

    # COMP: R11 + C12
    footprints.append(footprint_0805("R11", "10k", 54, 26, 0,
                                     17, "COMP1", 13, "FB1_MID"))
    footprints.append(footprint_0805("C12", "4.7n", 58, 26, 90,
                                     17, "COMP1", 1, "GND"))

    # ============================================================
    # -12V Inverting Converter Section (lower-right area)
    # ============================================================
    u3_x, u3_y = 48, 45
    u3_nets = {
        1: (2, "+20V"),       # VIN
        2: (20, "BOOT2"),     # BOOT
        3: (12, "SW2"),       # SW
        4: (16, "EN2_MID"),   # EN
        5: (0, ""),           # RT/CLK
        6: (0, ""),           # SS/TR
        7: (18, "COMP2"),     # COMP
        8: (14, "FB2_MID"),   # FB
        9: (4, "-12V_RAW"),   # GND pin → -12V_RAW (inverting topology!)
    }
    footprints.append(footprint_soic8_powerpad("U3", "TPS54560", u3_x, u3_y, 0, u3_nets))

    # Input caps C13, C14 (between +20V and -12V_RAW!)
    footprints.append(footprint_1210("C13", "10u/50V", 42, 39, 0,
                                     2, "+20V", 4, "-12V_RAW"))
    footprints.append(footprint_1210("C14", "10u/50V", 42, 43, 0,
                                     2, "+20V", 4, "-12V_RAW"))

    # BOOT cap C18
    footprints.append(footprint_0805("C18", "10n", 54, 41, 0,
                                     20, "BOOT2", 12, "SW2"))

    # L2 inductor (SW → GND in inverting topology)
    footprints.append(footprint_inductor_12mm("L2", "22uH", 62, 45, 0,
                                               12, "SW2", 1, "GND"))

    # Output caps C15, C16, C17 (between GND and -12V_RAW)
    footprints.append(footprint_electrolytic_8mm("C15", "100u/25V", 72, 39, 0,
                                                  1, "GND", 4, "-12V_RAW"))
    footprints.append(footprint_1210("C16", "22u/25V", 72, 47, 0,
                                     1, "GND", 4, "-12V_RAW"))
    footprints.append(footprint_0805("C17", "100n", 72, 51, 0,
                                     1, "GND", 4, "-12V_RAW"))

    # FB divider: R12 (top, GND to FB), R13 (bottom, FB to -12V_RAW)
    footprints.append(footprint_0805("R12", "100k", 56, 49, 90,
                                     1, "GND", 14, "FB2_MID"))
    footprints.append(footprint_0805("R13", "7.15k", 56, 53, 90,
                                     14, "FB2_MID", 4, "-12V_RAW"))

    # EN divider: R14 (+20V to EN), R15 (EN to -12V_RAW)
    footprints.append(footprint_0805("R14", "100k", 40, 47, 90,
                                     2, "+20V", 16, "EN2_MID"))
    footprints.append(footprint_0805("R15", "18.7k", 40, 51, 90,
                                     16, "EN2_MID", 4, "-12V_RAW"))

    # RT/CLK: R16 to -12V_RAW
    footprints.append(footprint_0805("R16", "51.1k", 38, 45, 90,
                                     0, "", 4, "-12V_RAW"))

    # SS/TR: C19 to -12V_RAW
    footprints.append(footprint_0805("C19", "1n", 38, 41, 90,
                                     0, "", 4, "-12V_RAW"))

    # COMP: R17 + C20
    footprints.append(footprint_0805("R17", "10k", 54, 53, 0,
                                     18, "COMP2", 14, "FB2_MID"))
    footprints.append(footprint_0805("C20", "4.7n", 58, 53, 90,
                                     18, "COMP2", 4, "-12V_RAW"))

    # ============================================================
    # Output π-Filters
    # ============================================================
    # +12V filter: FB1, C21, C22, C23
    footprints.append(footprint_0805("FB1", "10uH/3A", 72, 8, 0,
                                     3, "+12V_RAW", 5, "+12V"))
    footprints.append(footprint_electrolytic_8mm("C21", "100u/25V", 76, 3, 90,
                                                  5, "+12V", 1, "GND"))
    footprints.append(footprint_0805("C22", "10u/25V", 76, 8, 0,
                                     5, "+12V", 1, "GND"))
    footprints.append(footprint_0805("C23", "100n", 76, 10, 0,
                                     5, "+12V", 1, "GND"))

    # -12V filter: FB2, C24, C25, C26
    footprints.append(footprint_0805("FB2", "10uH/3A", 72, 55, 0,
                                     4, "-12V_RAW", 6, "-12V"))
    footprints.append(footprint_electrolytic_8mm("C24", "100u/25V", 76, 57, 90,
                                                  1, "GND", 6, "-12V"))
    footprints.append(footprint_0805("C25", "10u/25V", 76, 53, 0,
                                     1, "GND", 6, "-12V"))
    footprints.append(footprint_0805("C26", "100n", 76, 55, 0,
                                     1, "GND", 6, "-12V"))

    # ============================================================
    # Output Connectors
    # ============================================================
    # J2 — Eurorack 2x5 header
    # Pins: 1,2=-12V; 3,4,5,6,7,8=GND; 9,10=+12V
    j2_nets = {
        1: (6, "-12V"), 2: (6, "-12V"),
        3: (1, "GND"), 4: (1, "GND"), 5: (1, "GND"),
        6: (1, "GND"), 7: (1, "GND"), 8: (1, "GND"),
        9: (5, "+12V"), 10: (5, "+12V"),
    }
    footprints.append(footprint_pin_header_2x5("J2", 10, 48, 0, j2_nets))

    # J3 — Screw terminal (1=+12V, 2=GND, 3=-12V)
    j3_nets = {1: (5, "+12V"), 2: (1, "GND"), 3: (6, "-12V")}
    footprints.append(footprint_screw_terminal_3pos("J3", 10, 57, 0, j3_nets))

    # ============================================================
    # LEDs
    # ============================================================
    # R18 + LED1 (power, from +20V to GND)
    footprints.append(footprint_0805("R18", "1k", 5, 46, 90, 2, "+20V", 0, ""))
    footprints.append(footprint_0805("LED1", "Green", 5, 50, 90, 0, "", 1, "GND"))

    # R19 + LED2 (+12V indicator)
    footprints.append(footprint_0805("R19", "1k", 8, 46, 90, 5, "+12V", 0, ""))
    footprints.append(footprint_0805("LED2", "Green", 8, 50, 90, 0, "", 1, "GND"))

    # R20 + LED3 (-12V indicator, GND → R → LED → -12V)
    footprints.append(footprint_0805("R20", "1k", 11, 46, 90, 1, "GND", 0, ""))
    footprints.append(footprint_0805("LED3", "Red", 11, 50, 90, 0, "", 6, "-12V"))

    # ============================================================
    # Key power traces (wide traces for current paths)
    # ============================================================
    pw = 2.5  # power trace width
    sw = 0.5  # signal trace width

    # +20V bus from CH224K area to both converters
    traces_list.append(trace(33, 26, 42, 12, pw, "F.Cu", 2))   # +20V to C5
    traces_list.append(trace(33, 28, 42, 16, pw, "F.Cu", 2))   # +20V to C6
    traces_list.append(trace(42, 12, 45.3, 16.095, pw, "F.Cu", 2))  # C5 to U2 VIN
    traces_list.append(trace(42, 39, 45.3, 43.095, pw, "F.Cu", 2))  # C13 to U3 VIN
    traces_list.append(trace(33, 30, 42, 39, pw, "F.Cu", 2))   # +20V to C13
    traces_list.append(trace(42, 43, 42, 39, pw, "F.Cu", 2))   # C14 to +20V junction

    # SW1 trace: U2 SW → L1
    traces_list.append(trace(50.67, 18.635, 54, 14, 1.5, "F.Cu", 11))  # U2.SW to BOOT cap area
    traces_list.append(trace(54, 14, 57.5, 18, 1.5, "F.Cu", 11))      # to L1 pin 1
    traces_list.append(trace(50.67, 18.635, 57.5, 18, 1.5, "F.Cu", 11))

    # +12V_RAW from L1 output to filter and caps
    traces_list.append(trace(66.5, 18, 72, 12, pw, "F.Cu", 3))  # L1 out to C7
    traces_list.append(trace(72, 12, 72, 20, pw, "F.Cu", 3))    # C7 to C8
    traces_list.append(trace(72, 20, 72, 24, pw, "F.Cu", 3))    # C8 to C9
    traces_list.append(trace(72, 8, 72, 12, pw, "F.Cu", 3))     # FB1 to C7 junction

    # SW2 trace: U3 SW → L2
    traces_list.append(trace(50.67, 45.635, 54, 41, 1.5, "F.Cu", 12))
    traces_list.append(trace(54, 41, 57.5, 45, 1.5, "F.Cu", 12))
    traces_list.append(trace(50.67, 45.635, 57.5, 45, 1.5, "F.Cu", 12))

    # GND from L2 output to caps (inverting topology)
    traces_list.append(trace(66.5, 45, 72, 39, pw, "F.Cu", 1))

    # -12V_RAW traces
    traces_list.append(trace(72, 39, 72, 47, pw, "F.Cu", 4))   # C15 to C16 (-12V side)
    traces_list.append(trace(72, 47, 72, 51, pw, "F.Cu", 4))   # C16 to C17
    traces_list.append(trace(72, 51, 72, 55, pw, "F.Cu", 4))   # to FB2

    # +12V output from FB1 to connectors
    traces_list.append(trace(76, 8, 76, 10, pw, "F.Cu", 5))    # FB1 out to C22/C23

    # -12V output from FB2 to connectors
    traces_list.append(trace(76, 55, 76, 53, pw, "F.Cu", 6))   # FB2 out

    # ── GND vias (stitching) ──
    gnd_via_positions = [
        (15, 15), (25, 15), (35, 15), (45, 8), (55, 8), (65, 8),
        (15, 45), (25, 45), (35, 55), (45, 55), (55, 55), (65, 55),
        (5, 30), (20, 55), (30, 55), (50, 30), (60, 30), (70, 30),
        (48, 22), (48, 49),  # Under TPS54560 thermal pads
    ]
    for gx, gy in gnd_via_positions:
        vias_list.append(via(gx, gy, 0.4, 0.8, 1))

    # ============================================================
    # Ground zone
    # ============================================================
    zone_str = ground_zone()

    # ============================================================
    # Assemble PCB file
    # ============================================================
    pcb = f"""(kicad_pcb (version 20221018) (generator "synth_psu_pcb_generator")

  (general
    (thickness 1.6)
  )

  (paper "A4")

  (title_block
    (title "Synth PSU ±12V/3A")
    (date "2026-03-04")
    (rev "1.0")
  )

  (layers
    (0 "F.Cu" signal)
    (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive")
    (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user)
    (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user "B.Mask")
    (39 "F.Mask" user "F.Mask")
    (40 "Dwgs.User" user "User.Drawings")
    (41 "Cmts.User" user "User.Comments")
    (42 "Eco1.User" user "User.Eco1")
    (43 "Eco2.User" user "User.Eco2")
    (44 "Edge.Cuts" user)
    (45 "Margin" user)
    (46 "B.CrtYd" user "B.Courtyard")
    (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user "B.Fabrication")
    (49 "F.Fab" user "F.Fabrication")
  )

  (setup
    (pad_to_mask_clearance 0.05)
    (aux_axis_origin 0 0)
    (pcbplotparams
      (layerselection 0x00010fc_ffffffff)
      (plot_on_all_layers_selection 0x0000000_00000000)
      (disableapertmacros false)
      (usegerberextensions true)
      (usegerberattributes true)
      (usegerberadvancedattributes true)
      (creategerberjobfile true)
      (gerberprecision 6)
      (svgprecision 4)
      (excludeedgelayer true)
      (plotframeref false)
      (viasonmask false)
      (mode 1)
      (useauxorigin false)
      (hpglpennumber 1)
      (hpglpenspeed 20)
      (hpglpendiameter 15.000000)
      (dxfpolygonmode true)
      (dxfimperialunits true)
      (dxfusepcbnewfont true)
      (psnegative false)
      (psa4output false)
      (plotreference true)
      (plotvalue true)
      (plotinvisibletext false)
      (sketchpadsonfab false)
      (subtractmaskfromsilk true)
      (outputformat 1)
      (mirror false)
      (drillshape 0)
      (scaleselection 1)
      (outputdirectory "../gerber/")
    )
  )

{net_defs()}

{"".join(footprints)}

{"".join(graphics)}

{"".join(traces_list)}

{"".join(vias_list)}

{zone_str}

)
"""
    return pcb


def main():
    pcb = build_pcb()
    out = os.path.abspath(OUTPUT_PATH)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w') as f:
        f.write(pcb)
    print(f"PCB layout written to {out}")
    print(f"  File size: {os.path.getsize(out)} bytes")


if __name__ == "__main__":
    main()
