#!/usr/bin/env python3
"""
Generate KiCad 7 schematic (.kicad_sch) for the Synth PSU ±12V/3A.

Produces a complete schematic with:
  - USB-C input + CH224K PD controller
  - TPS54560 +12V buck converter
  - TPS54560 -12V inverting buck-boost converter
  - Output π-filters, connectors, and status LEDs

The file is written as raw S-expression text (KiCad native format).
"""

import uuid
import os
import math

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), '..', 'kicad', 'synth-psu.kicad_sch')

def uid():
    return str(uuid.uuid4())

# ──────────────────────────────────────────────────────────────
# Symbol helper: creates a schematic symbol instance
# ──────────────────────────────────────────────────────────────
def sym(ref, lib, value, x, y, rotation=0, mirror="", unit=1, pins=None, extra_props=None):
    """Return an S-expression string for a placed schematic symbol."""
    u = uid()
    angle_deg = rotation  # KiCad uses degrees

    mirror_str = ""
    if mirror == "x":
        mirror_str = "(mirror x)"
    elif mirror == "y":
        mirror_str = "(mirror y)"

    props = f"""
    (property "Reference" "{ref}" (at 0 -1.5 0)
      (effects (font (size 1.27 1.27)) (justify left)))
    (property "Value" "{value}" (at 0 -3.5 0)
      (effects (font (size 1.27 1.27)) (justify left)))
    (property "Footprint" "" (at 0 0 0)
      (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0)
      (effects (font (size 1.27 1.27)) hide))"""

    if extra_props:
        for pname, pval in extra_props.items():
            props += f"""
    (property "{pname}" "{pval}" (at 0 0 0)
      (effects (font (size 1.27 1.27)) hide))"""

    pin_section = ""
    if pins:
        for pnum, pname in pins.items():
            pin_section += f"""
    (pin "{pnum}" (uuid "{uid()}"))"""

    return f"""
  (symbol (lib_id "{lib}") (at {x} {y} {angle_deg}) {mirror_str} (unit {unit})
    (in_bom yes) (on_board yes) (dnp no)
    (uuid "{u}")
    {props}
    {pin_section}
  )"""


# ──────────────────────────────────────────────────────────────
# Wire, label, power-flag helpers
# ──────────────────────────────────────────────────────────────
def wire(x1, y1, x2, y2):
    return f"""
  (wire (pts (xy {x1} {y1}) (xy {x2} {y2}))
    (stroke (width 0) (type default))
    (uuid "{uid()}")
  )"""

def bus_entry(x, y):
    return ""

def label(name, x, y, rotation=0):
    return f"""
  (label "{name}" (at {x} {y} {rotation}) (fields_autoplaced)
    (effects (font (size 1.27 1.27)))
    (uuid "{uid()}")
  )"""

def global_label(name, x, y, rotation=0, shape="passive"):
    return f"""
  (global_label "{name}" (shape {shape}) (at {x} {y} {rotation}) (fields_autoplaced)
    (effects (font (size 1.27 1.27)))
    (uuid "{uid()}")
    (property "Intersheetref" "${{INTERSHEET_REFS}}" (at 0 0 0)
      (effects (font (size 1.27 1.27)) hide))
  )"""

def pwr_flag(name, x, y, rotation=0):
    """Power symbol (VCC, GND, +12V, etc.)"""
    return f"""
  (global_label "{name}" (shape passive) (at {x} {y} {rotation}) (fields_autoplaced)
    (effects (font (size 1.27 1.27)))
    (uuid "{uid()}")
    (property "Intersheetref" "${{INTERSHEET_REFS}}" (at 0 0 0)
      (effects (font (size 1.27 1.27)) hide))
  )"""

def junction(x, y):
    return f"""
  (junction (at {x} {y}) (diameter 0) (color 0 0 0 0)
    (uuid "{uid()}")
  )"""

def no_connect(x, y):
    return f"""
  (no_connect (at {x} {y}) (uuid "{uid()}"))"""

def text_note(x, y, text):
    return f"""
  (text "{text}" (at {x} {y} 0)
    (effects (font (size 2 2)))
    (uuid "{uid()}")
  )"""


# ──────────────────────────────────────────────────────────────
# Library symbols (inline definitions for standalone schematic)
# ──────────────────────────────────────────────────────────────
def lib_symbol_resistor():
    return """
    (symbol "Device:R" (pin_numbers hide) (pin_names hide) (in_bom yes) (on_board yes)
      (property "Reference" "R" (at 2.032 0 90) (effects (font (size 1.27 1.27))))
      (property "Value" "R" (at 0 0 90) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at -1.778 0 90) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "R_0_1"
        (rectangle (start -1.016 -2.54) (end 1.016 2.54) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "R_1_1"
        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_capacitor():
    return """
    (symbol "Device:C" (pin_numbers hide) (pin_names hide) (in_bom yes) (on_board yes)
      (property "Reference" "C" (at 0.635 2.54 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Value" "C" (at 0.635 -2.54 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Footprint" "" (at 0.9652 -3.81 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "C_0_1"
        (polyline (pts (xy -2.032 -0.762) (xy 2.032 -0.762)) (stroke (width 0.508) (type default)) (fill (type none)))
        (polyline (pts (xy -2.032 0.762) (xy 2.032 0.762)) (stroke (width 0.508) (type default)) (fill (type none)))
      )
      (symbol "C_1_1"
        (pin passive line (at 0 3.81 270) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 0 -3.81 90) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_capacitor_polarized():
    return """
    (symbol "Device:CP" (pin_numbers hide) (pin_names hide) (in_bom yes) (on_board yes)
      (property "Reference" "C" (at 0.635 2.54 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Value" "CP" (at 0.635 -2.54 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Footprint" "" (at 0.9652 -3.81 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "CP_0_1"
        (polyline (pts (xy -2.032 0.762) (xy 2.032 0.762)) (stroke (width 0.508) (type default)) (fill (type none)))
        (polyline (pts (xy -2.032 -0.762) (xy -2.032 -0.762) (xy 2.032 -0.762)) (stroke (width 0.508) (type default)) (fill (type none)))
        (polyline (pts (xy -1.27 1.524) (xy -0.508 1.524)) (stroke (width 0.254) (type default)) (fill (type none)))
        (polyline (pts (xy -0.889 1.905) (xy -0.889 1.143)) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "CP_1_1"
        (pin passive line (at 0 3.81 270) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 0 -3.81 90) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_inductor():
    return """
    (symbol "Device:L" (pin_numbers hide) (pin_names hide) (in_bom yes) (on_board yes)
      (property "Reference" "L" (at -1.016 0 90) (effects (font (size 1.27 1.27))))
      (property "Value" "L" (at 1.524 0 90) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "L_0_1"
        (arc (start 0 -2.54) (mid 0.635 -1.905) (end 0 -1.27) (stroke (width 0.254) (type default)) (fill (type none)))
        (arc (start 0 -1.27) (mid 0.635 -0.635) (end 0 0) (stroke (width 0.254) (type default)) (fill (type none)))
        (arc (start 0 0) (mid 0.635 0.635) (end 0 1.27) (stroke (width 0.254) (type default)) (fill (type none)))
        (arc (start 0 1.27) (mid 0.635 1.905) (end 0 2.54) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "L_1_1"
        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_ferrite_bead():
    return """
    (symbol "Device:FerriteBead" (pin_numbers hide) (pin_names hide) (in_bom yes) (on_board yes)
      (property "Reference" "FB" (at -1.016 0 90) (effects (font (size 1.27 1.27))))
      (property "Value" "FerriteBead" (at 1.524 0 90) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "FerriteBead_0_1"
        (polyline (pts (xy -1.016 -2.54) (xy -1.016 2.54) (xy 1.016 2.54) (xy 1.016 -2.54) (xy -1.016 -2.54)) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "FerriteBead_1_1"
        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_led():
    return """
    (symbol "Device:LED" (pin_names hide) (in_bom yes) (on_board yes)
      (property "Reference" "LED" (at 0 2.54 0) (effects (font (size 1.27 1.27))))
      (property "Value" "LED" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "LED_0_1"
        (polyline (pts (xy -1.27 1.27) (xy -1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
        (polyline (pts (xy -1.27 0) (xy 1.27 0)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27) (xy -1.27 0) (xy 1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "LED_1_1"
        (pin passive line (at -3.81 0 0) (length 2.54) (name "A" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 3.81 0 180) (length 2.54) (name "K" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_diode_tvs():
    return """
    (symbol "Device:D_TVS" (pin_names hide) (in_bom yes) (on_board yes)
      (property "Reference" "D" (at 0 2.54 0) (effects (font (size 1.27 1.27))))
      (property "Value" "D_TVS" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "D_TVS_0_1"
        (polyline (pts (xy -1.27 1.27) (xy -1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
        (polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27) (xy -1.27 0) (xy 1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "D_TVS_1_1"
        (pin passive line (at -3.81 0 0) (length 2.54) (name "A" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 3.81 0 180) (length 2.54) (name "K" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_fuse():
    return """
    (symbol "Device:Polyfuse" (pin_numbers hide) (pin_names hide) (in_bom yes) (on_board yes)
      (property "Reference" "F" (at 2.032 0 90) (effects (font (size 1.27 1.27))))
      (property "Value" "Polyfuse" (at 0 0 90) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "Polyfuse_0_1"
        (rectangle (start -1.016 -2.54) (end 1.016 2.54) (stroke (width 0.254) (type default)) (fill (type none)))
        (polyline (pts (xy -0.762 2.54) (xy 0.762 -2.54)) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "Polyfuse_1_1"
        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_usb_c():
    """Simplified USB-C connector symbol with VBUS, GND, CC1, CC2, shield."""
    return """
    (symbol "Connector:USB_C_Receptacle_Simple" (in_bom yes) (on_board yes)
      (property "Reference" "J" (at 0 12.7 0) (effects (font (size 1.27 1.27))))
      (property "Value" "USB_C" (at 0 -12.7 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "USB_C_Receptacle_Simple_0_1"
        (rectangle (start -7.62 11.43) (end 7.62 -11.43) (stroke (width 0.254) (type default)) (fill (type background)))
      )
      (symbol "USB_C_Receptacle_Simple_1_1"
        (pin power_out line (at 11.43 8.89 180) (length 3.81) (name "VBUS" (effects (font (size 1.27 1.27)))) (number "A4" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 11.43 3.81 180) (length 3.81) (name "CC1" (effects (font (size 1.27 1.27)))) (number "A5" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 11.43 -1.27 180) (length 3.81) (name "CC2" (effects (font (size 1.27 1.27)))) (number "B5" (effects (font (size 1.27 1.27)))))
        (pin power_out line (at 11.43 -6.35 180) (length 3.81) (name "GND" (effects (font (size 1.27 1.27)))) (number "A1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 11.43 -8.89 180) (length 3.81) (name "SHIELD" (effects (font (size 1.27 1.27)))) (number "S1" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_ch224k():
    """CH224K USB PD sink controller (ESSOP-10 / SOP-16 simplified)."""
    return """
    (symbol "custom:CH224K" (in_bom yes) (on_board yes)
      (property "Reference" "U" (at 0 11.43 0) (effects (font (size 1.27 1.27))))
      (property "Value" "CH224K" (at 0 -11.43 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "CH224K_0_1"
        (rectangle (start -7.62 10.16) (end 7.62 -10.16) (stroke (width 0.254) (type default)) (fill (type background)))
      )
      (symbol "CH224K_1_1"
        (pin power_in line (at -11.43 7.62 0) (length 3.81) (name "VIN" (effects (font (size 1.27 1.27)))) (number "8" (effects (font (size 1.27 1.27)))))
        (pin power_out line (at 11.43 7.62 180) (length 3.81) (name "VOUT" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
        (pin input line (at -11.43 2.54 0) (length 3.81) (name "CC1" (effects (font (size 1.27 1.27)))) (number "7" (effects (font (size 1.27 1.27)))))
        (pin input line (at -11.43 0 0) (length 3.81) (name "CC2" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27)))))
        (pin input line (at 11.43 2.54 180) (length 3.81) (name "CFG1" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
        (pin input line (at 11.43 0 180) (length 3.81) (name "CFG2" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
        (pin input line (at 11.43 -2.54 180) (length 3.81) (name "CFG3" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin output line (at 11.43 -5.08 180) (length 3.81) (name "PG" (effects (font (size 1.27 1.27)))) (number "10" (effects (font (size 1.27 1.27)))))
        (pin power_in line (at 0 -13.97 90) (length 3.81) (name "GND" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
        (pin power_in line (at -11.43 -5.08 0) (length 3.81) (name "VDD" (effects (font (size 1.27 1.27)))) (number "9" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_tps54560():
    """TPS54560DDA — 60V 5A synchronous buck converter (SOIC-8 with PowerPAD)."""
    return """
    (symbol "custom:TPS54560" (in_bom yes) (on_board yes)
      (property "Reference" "U" (at 0 13.97 0) (effects (font (size 1.27 1.27))))
      (property "Value" "TPS54560" (at 0 -13.97 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "https://www.ti.com/lit/ds/symlink/tps54560.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "TPS54560_0_1"
        (rectangle (start -10.16 12.7) (end 10.16 -12.7) (stroke (width 0.254) (type default)) (fill (type background)))
      )
      (symbol "TPS54560_1_1"
        (pin power_in line (at -13.97 10.16 0) (length 3.81) (name "VIN" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin output line (at 13.97 10.16 180) (length 3.81) (name "BOOT" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
        (pin output line (at 13.97 5.08 180) (length 3.81) (name "SW" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
        (pin input line (at -13.97 5.08 0) (length 3.81) (name "EN" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
        (pin input line (at -13.97 0 0) (length 3.81) (name "RT/CLK" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
        (pin input line (at -13.97 -5.08 0) (length 3.81) (name "SS/TR" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27)))))
        (pin input line (at 13.97 -5.08 180) (length 3.81) (name "COMP" (effects (font (size 1.27 1.27)))) (number "7" (effects (font (size 1.27 1.27)))))
        (pin input line (at 13.97 0 180) (length 3.81) (name "FB" (effects (font (size 1.27 1.27)))) (number "8" (effects (font (size 1.27 1.27)))))
        (pin power_in line (at 0 -16.51 90) (length 3.81) (name "GND" (effects (font (size 1.27 1.27)))) (number "9" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_connector_2x5():
    return """
    (symbol "Connector:Conn_02x05_Odd_Even" (in_bom yes) (on_board yes)
      (property "Reference" "J" (at 1.27 7.62 0) (effects (font (size 1.27 1.27))))
      (property "Value" "Conn_02x05" (at 1.27 -7.62 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "Conn_02x05_Odd_Even_1_1"
        (rectangle (start -3.81 6.35) (end 3.81 -6.35) (stroke (width 0.254) (type default)) (fill (type background)))
        (pin passive line (at -7.62 5.08 0) (length 3.81) (name "Pin_1" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 7.62 5.08 180) (length 3.81) (name "Pin_2" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
        (pin passive line (at -7.62 2.54 0) (length 3.81) (name "Pin_3" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 7.62 2.54 180) (length 3.81) (name "Pin_4" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
        (pin passive line (at -7.62 0 0) (length 3.81) (name "Pin_5" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 7.62 0 180) (length 3.81) (name "Pin_6" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27)))))
        (pin passive line (at -7.62 -2.54 0) (length 3.81) (name "Pin_7" (effects (font (size 1.27 1.27)))) (number "7" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 7.62 -2.54 180) (length 3.81) (name "Pin_8" (effects (font (size 1.27 1.27)))) (number "8" (effects (font (size 1.27 1.27)))))
        (pin passive line (at -7.62 -5.08 0) (length 3.81) (name "Pin_9" (effects (font (size 1.27 1.27)))) (number "9" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 7.62 -5.08 180) (length 3.81) (name "Pin_10" (effects (font (size 1.27 1.27)))) (number "10" (effects (font (size 1.27 1.27)))))
      )
    )"""

def lib_symbol_screw_terminal_3():
    return """
    (symbol "Connector:Screw_Terminal_01x03" (in_bom yes) (on_board yes)
      (property "Reference" "J" (at 0 5.08 0) (effects (font (size 1.27 1.27))))
      (property "Value" "Screw_Terminal_01x03" (at 0 -5.08 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "Screw_Terminal_01x03_1_1"
        (rectangle (start -2.54 3.81) (end 2.54 -3.81) (stroke (width 0.254) (type default)) (fill (type background)))
        (pin passive line (at -6.35 2.54 0) (length 3.81) (name "Pin_1" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at -6.35 0 0) (length 3.81) (name "Pin_2" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
        (pin passive line (at -6.35 -2.54 0) (length 3.81) (name "Pin_3" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
      )
    )"""


# ──────────────────────────────────────────────────────────────
# Build the full schematic
# ──────────────────────────────────────────────────────────────
def build_schematic():
    # Collect all parts
    symbols = []
    wires = []
    labels_list = []
    junctions_list = []
    notes = []

    # ============================================================
    # SECTION A: USB-C Input Stage (top-left area)
    # ============================================================
    bx, by = 25, 30  # base position for USB-C section

    # J1 — USB-C connector
    symbols.append(sym("J1", "Connector:USB_C_Receptacle_Simple", "USB-C", bx, by,
                        pins={"A4":"VBUS", "A5":"CC1", "B5":"CC2", "A1":"GND", "S1":"SHIELD"}))

    # F1 — Polyfuse on VBUS line
    symbols.append(sym("F1", "Device:Polyfuse", "5A", bx+20, by-8.89, rotation=90,
                        pins={"1":"1", "2":"2"}))

    # D1 — TVS diode (VBUS to GND)
    symbols.append(sym("D1", "Device:D_TVS", "SMBJ24A", bx+28, by-3, rotation=90,
                        pins={"1":"A", "2":"K"}))

    # C1 — 10µF/25V ceramic input cap
    symbols.append(sym("C1", "Device:C", "10u/25V", bx+33, by-3, rotation=0,
                        pins={"1":"1", "2":"2"}))

    # C2 — 100µF/25V electrolytic input cap
    symbols.append(sym("C2", "Device:CP", "100u/25V", bx+38, by-3, rotation=0,
                        pins={"1":"+", "2":"-"}))

    # Wires: J1 VBUS → F1 → VBUS_FUSED bus
    vbus_y = by - 8.89
    wires.append(wire(bx+11.43, by-8.89+8.89, bx+16, by))          # J1.VBUS right
    labels_list.append(global_label("VBUS_RAW", bx+16, by, 0, "passive"))
    wires.append(wire(bx+16, by, bx+16, vbus_y))
    wires.append(wire(bx+16, vbus_y, bx+20-3.81, vbus_y))         # to F1 pin1
    wires.append(wire(bx+20+3.81, vbus_y, bx+28, vbus_y))         # F1 pin2 to bus
    labels_list.append(global_label("VBUS", bx+42, vbus_y, 0, "passive"))
    wires.append(wire(bx+28, vbus_y, bx+42, vbus_y))

    # TVS + input caps to VBUS and GND
    gnd_y = by + 5
    wires.append(wire(bx+28, vbus_y, bx+28, by-3-3.81))           # TVS anode to VBUS
    wires.append(wire(bx+28, by-3+3.81, bx+28, gnd_y))            # TVS cathode to GND
    wires.append(wire(bx+33, by-3-3.81, bx+33, vbus_y))           # C1 top to VBUS
    wires.append(wire(bx+33, by-3+3.81, bx+33, gnd_y))            # C1 bottom to GND
    wires.append(wire(bx+38, by-3-3.81, bx+38, vbus_y))           # C2 top to VBUS
    wires.append(wire(bx+38, by-3+3.81, bx+38, gnd_y))            # C2 bottom to GND

    junctions_list.append(junction(bx+28, vbus_y))
    junctions_list.append(junction(bx+33, vbus_y))
    junctions_list.append(junction(bx+28, gnd_y))
    junctions_list.append(junction(bx+33, gnd_y))

    labels_list.append(global_label("GND", bx+28, gnd_y, 270, "passive"))

    # J1 CC1, CC2 labels
    labels_list.append(global_label("CC1", bx+11.43, by+3.81-8.89+8.89, 0, "passive"))
    labels_list.append(global_label("CC2", bx+11.43, by-1.27-8.89+8.89, 0, "passive"))

    # J1 GND
    wires.append(wire(bx+11.43, by-6.35, bx+15, by-6.35))
    wires.append(wire(bx+15, by-6.35, bx+15, gnd_y))
    labels_list.append(global_label("GND", bx+15, gnd_y, 270, "passive"))

    # J1 SHIELD to GND
    wires.append(wire(bx+11.43, by-8.89, bx+15, by-8.89))
    wires.append(wire(bx+15, by-8.89, bx+15, by-6.35))
    junctions_list.append(junction(bx+15, by-6.35))

    # ============================================================
    # SECTION B: CH224K PD Controller (right of USB-C)
    # ============================================================
    cx, cy = 80, 30

    symbols.append(sym("U1", "custom:CH224K", "CH224K", cx, cy,
                        pins={"8":"VIN", "2":"VOUT", "7":"CC1", "6":"CC2",
                              "5":"CFG1", "3":"CFG2", "1":"CFG3", "10":"PG",
                              "4":"GND", "9":"VDD"}))

    # VIN from VBUS
    labels_list.append(global_label("VBUS", cx-11.43-4, cy+7.62, 180, "passive"))
    wires.append(wire(cx-11.43-4, cy+7.62, cx-11.43, cy+7.62))

    # VOUT → 20V bus
    labels_list.append(global_label("+20V", cx+11.43+4, cy+7.62, 0, "passive"))
    wires.append(wire(cx+11.43, cy+7.62, cx+11.43+4, cy+7.62))

    # CC1, CC2 inputs with 5.1k resistors to GND
    # R4 on CC1
    symbols.append(sym("R4", "Device:R", "5.1k", cx-20, cy+2.54, rotation=0,
                        pins={"1":"1", "2":"2"}))
    labels_list.append(global_label("CC1", cx-20, cy+2.54-3.81-2, 90, "passive"))
    wires.append(wire(cx-20, cy+2.54-3.81, cx-20, cy+2.54-3.81-2))
    wires.append(wire(cx-20, cy+2.54+3.81, cx-20, cy+2.54+6))
    labels_list.append(global_label("GND", cx-20, cy+2.54+6, 270, "passive"))
    wires.append(wire(cx-11.43, cy+2.54, cx-20, cy+2.54-3.81))  # connect to CH224K CC1

    # R5 on CC2
    symbols.append(sym("R5", "Device:R", "5.1k", cx-25, cy, rotation=0,
                        pins={"1":"1", "2":"2"}))
    labels_list.append(global_label("CC2", cx-25, cy-3.81-2, 90, "passive"))
    wires.append(wire(cx-25, cy-3.81, cx-25, cy-3.81-2))
    wires.append(wire(cx-25, cy+3.81, cx-25, cy+6))
    labels_list.append(global_label("GND", cx-25, cy+6, 270, "passive"))
    wires.append(wire(cx-11.43, cy, cx-25, cy-3.81))  # connect to CH224K CC2

    # CFG1, CFG2, CFG3 — tied to VDD through 0Ω bridges for 20V selection
    # R1 (CFG1 to VDD)
    symbols.append(sym("R1", "Device:R", "0R", cx+20, cy+2.54, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(cx+11.43, cy+2.54, cx+20, cy+2.54-3.81))
    labels_list.append(global_label("+20V", cx+20, cy+2.54-3.81-2, 90, "passive"))
    wires.append(wire(cx+20, cy+2.54-3.81, cx+20, cy+2.54-3.81-2))

    # R2 (CFG2)
    symbols.append(sym("R2", "Device:R", "0R", cx+25, cy, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(cx+11.43, cy, cx+25, cy-3.81))
    labels_list.append(global_label("+20V", cx+25, cy-3.81-2, 90, "passive"))
    wires.append(wire(cx+25, cy-3.81, cx+25, cy-3.81-2))

    # R3 (CFG3)
    symbols.append(sym("R3", "Device:R", "0R", cx+30, cy-2.54, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(cx+11.43, cy-2.54, cx+30, cy-2.54-3.81))
    labels_list.append(global_label("+20V", cx+30, cy-2.54-3.81-2, 90, "passive"))
    wires.append(wire(cx+30, cy-2.54-3.81, cx+30, cy-2.54-3.81-2))

    # R1,R2,R3 bottom to GND (these are 0R bridges — other end goes to GND for unused)
    # Actually for 20V: all CFG high. So top of 0R → VDD/+20V, bottom → CFG pin.
    # The "bottom" (pin 2) of R1,R2,R3 not needed to GND — they're just bridges from +20V to CFG.
    # We already wired CFG→R_pin1 above. Connect R_pin2 to +20V.
    # Actually wait — let me reconsider. The 0R resistor bridges CFG to +20V.
    # pin1 (top) goes to +20V, pin2 (bottom) goes to CFG pin.
    # The wire from CFG pin to R bottom is already drawn (cx+11.43→cx+20 etc.)
    # Just need to close R1 pin2 paths. Already done via the label above pin1 → +20V.

    # VDD — CH224K VDD pin (pin 9) with decoupling caps C3, C4
    vdd_x = cx - 11.43
    vdd_y = cy - 5.08
    symbols.append(sym("C3", "Device:C", "1u", cx-16, cy-10, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("C4", "Device:C", "100n", cx-21, cy-10, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(vdd_x, vdd_y, cx-16, vdd_y))
    wires.append(wire(cx-16, vdd_y, cx-16, cy-10-3.81))
    wires.append(wire(cx-16, cy-10+3.81, cx-16, cy-10+6))
    labels_list.append(global_label("GND", cx-16, cy-10+6, 270, "passive"))
    wires.append(wire(cx-21, cy-10-3.81, cx-21, vdd_y))
    wires.append(wire(cx-21, vdd_y, cx-16, vdd_y))
    junctions_list.append(junction(cx-16, vdd_y))
    wires.append(wire(cx-21, cy-10+3.81, cx-21, cy-10+6))
    labels_list.append(global_label("GND", cx-21, cy-10+6, 270, "passive"))

    # GND pin of CH224K
    wires.append(wire(cx, cy+13.97-13.97+10.16+3.81, cx, cy+16))
    labels_list.append(global_label("GND", cx, cy+16, 270, "passive"))

    # PG pin — leave as no-connect or add pull-up
    # For simplicity, connect PG to LED1 (power-good indicator)
    labels_list.append(label("PG", cx+11.43+2, cy-5.08))
    wires.append(wire(cx+11.43, cy-5.08, cx+11.43+2, cy-5.08))

    # ============================================================
    # SECTION C: +12V Buck Converter TPS54560
    # ============================================================
    ux, uy = 45, 85  # center of U2

    symbols.append(sym("U2", "custom:TPS54560", "TPS54560", ux, uy,
                        pins={"1":"VIN", "2":"BOOT", "3":"SW", "4":"EN",
                              "5":"RT/CLK", "6":"SS/TR", "7":"COMP", "8":"FB", "9":"GND"}))

    notes.append(text_note(ux-15, uy-20, "+12V BUCK CONVERTER"))

    # VIN — from +20V
    labels_list.append(global_label("+20V", ux-13.97-4, uy+10.16, 180, "passive"))
    wires.append(wire(ux-13.97-4, uy+10.16, ux-13.97, uy+10.16))

    # Input caps C5, C6 near VIN
    symbols.append(sym("C5", "Device:C", "10u/50V", ux-22, uy+5, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("C6", "Device:C", "10u/50V", ux-27, uy+5, rotation=0,
                        pins={"1":"1", "2":"2"}))
    vin_bus_y = uy + 10.16
    wires.append(wire(ux-22, uy+5-3.81, ux-22, vin_bus_y))
    wires.append(wire(ux-27, uy+5-3.81, ux-27, vin_bus_y))
    wires.append(wire(ux-22, vin_bus_y, ux-13.97-4, vin_bus_y))
    wires.append(wire(ux-27, vin_bus_y, ux-22, vin_bus_y))
    junctions_list.append(junction(ux-22, vin_bus_y))
    wires.append(wire(ux-22, uy+5+3.81, ux-22, uy+14))
    wires.append(wire(ux-27, uy+5+3.81, ux-27, uy+14))
    labels_list.append(global_label("GND", ux-22, uy+14, 270, "passive"))
    labels_list.append(global_label("GND", ux-27, uy+14, 270, "passive"))

    # BOOT cap C10
    symbols.append(sym("C10", "Device:C", "10n", ux+20, uy+10.16, rotation=90,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ux+13.97, uy+10.16, ux+20-3.81, uy+10.16))  # BOOT pin to C10
    # C10 other end connects to SW
    wires.append(wire(ux+20+3.81, uy+10.16, ux+28, uy+10.16))
    wires.append(wire(ux+28, uy+10.16, ux+28, uy+5.08))
    labels_list.append(label("SW1", ux+28, uy+5.08))

    # SW pin → inductor L1 → output
    wires.append(wire(ux+13.97, uy+5.08, ux+28, uy+5.08))
    junctions_list.append(junction(ux+28, uy+5.08))

    # L1 inductor
    symbols.append(sym("L1", "Device:L", "15uH", ux+35, uy+5.08, rotation=90,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ux+28, uy+5.08, ux+35-3.81, uy+5.08))
    # L1 output
    out12_x = ux + 45
    wires.append(wire(ux+35+3.81, uy+5.08, out12_x, uy+5.08))
    labels_list.append(global_label("+12V_RAW", out12_x, uy+5.08, 0, "passive"))

    # Output caps C7 (electrolytic), C8 (ceramic), C9 (100nF)
    symbols.append(sym("C7", "Device:CP", "100u/25V", out12_x-3, uy+12, rotation=0,
                        pins={"1":"+", "2":"-"}))
    symbols.append(sym("C8", "Device:C", "22u/25V", out12_x+2, uy+12, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("C9", "Device:C", "100n", out12_x+7, uy+12, rotation=0,
                        pins={"1":"1", "2":"2"}))

    for cap_x in [out12_x-3, out12_x+2, out12_x+7]:
        wires.append(wire(cap_x, uy+12-3.81, cap_x, uy+5.08))
        wires.append(wire(cap_x, uy+12+3.81, cap_x, uy+20))
        labels_list.append(global_label("GND", cap_x, uy+20, 270, "passive"))
        junctions_list.append(junction(cap_x, uy+5.08))

    # EN pin — voltage divider R8/R9 from +20V
    symbols.append(sym("R8", "Device:R", "100k", ux-22, uy-2, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("R9", "Device:R", "24.9k", ux-22, uy+5+10, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ux-13.97, uy+5.08, ux-22, uy+5.08))           # EN to divider mid
    wires.append(wire(ux-22, uy-2+3.81, ux-22, uy+5.08))
    junctions_list.append(junction(ux-22, uy+5.08))
    wires.append(wire(ux-22, uy+5+10-3.81, ux-22, uy+5.08))
    labels_list.append(global_label("+20V", ux-22, uy-2-3.81-2, 90, "passive"))
    wires.append(wire(ux-22, uy-2-3.81, ux-22, uy-2-3.81-2))
    wires.append(wire(ux-22, uy+5+10+3.81, ux-22, uy+5+10+6))
    labels_list.append(global_label("GND", ux-22, uy+5+10+6, 270, "passive"))

    # RT/CLK — R10 to GND
    symbols.append(sym("R10", "Device:R", "51.1k", ux-22, uy-7, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ux-13.97, uy, ux-22, uy))
    wires.append(wire(ux-22, uy, ux-22, uy-7+3.81))
    wires.append(wire(ux-22, uy-7-3.81, ux-22, uy-7-6))
    labels_list.append(global_label("GND", ux-22, uy-7-6, 90, "passive"))

    # SS/TR — C11 to GND
    symbols.append(sym("C11", "Device:C", "1n", ux-18, uy-12, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ux-13.97, uy-5.08, ux-18, uy-5.08))
    wires.append(wire(ux-18, uy-5.08, ux-18, uy-12+3.81))
    wires.append(wire(ux-18, uy-12-3.81, ux-18, uy-12-6))
    labels_list.append(global_label("GND", ux-18, uy-12-6, 90, "passive"))

    # FB — voltage divider R6 (top, to output) / R7 (bottom, to GND)
    symbols.append(sym("R6", "Device:R", "100k", ux+20, uy-3, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("R7", "Device:R", "7.15k", ux+20, uy+5, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ux+13.97, uy, ux+20, uy))
    wires.append(wire(ux+20, uy, ux+20, uy-3+3.81))
    wires.append(wire(ux+20, uy, ux+20, uy+5-3.81))
    junctions_list.append(junction(ux+20, uy))
    labels_list.append(global_label("+12V_RAW", ux+20, uy-3-3.81-2, 90, "passive"))
    wires.append(wire(ux+20, uy-3-3.81, ux+20, uy-3-3.81-2))
    wires.append(wire(ux+20, uy+5+3.81, ux+20, uy+5+6))
    labels_list.append(global_label("GND", ux+20, uy+5+6, 270, "passive"))

    # COMP — R11 + C12 network
    symbols.append(sym("R11", "Device:R", "10k", ux+20, uy-10, rotation=90,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("C12", "Device:C", "4.7n", ux+28, uy-8, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ux+13.97, uy-5.08, ux+20-3.81, uy-5.08))
    wires.append(wire(ux+20-3.81, uy-5.08, ux+20-3.81, uy-10))
    wires.append(wire(ux+20+3.81, uy-10, ux+28, uy-10))
    wires.append(wire(ux+28, uy-10, ux+28, uy-8-3.81))
    wires.append(wire(ux+28, uy-8+3.81, ux+28, uy))
    wires.append(wire(ux+28, uy, ux+20, uy))
    junctions_list.append(junction(ux+20, uy))

    # GND of U2
    wires.append(wire(ux, uy+16.51, ux, uy+20))
    labels_list.append(global_label("GND", ux, uy+20, 270, "passive"))

    # ============================================================
    # SECTION D: -12V Inverting Buck-Boost TPS54560
    # ============================================================
    ix, iy = 45, 145  # center of U3

    symbols.append(sym("U3", "custom:TPS54560", "TPS54560", ix, iy,
                        pins={"1":"VIN", "2":"BOOT", "3":"SW", "4":"EN",
                              "5":"RT/CLK", "6":"SS/TR", "7":"COMP", "8":"FB", "9":"GND"}))

    notes.append(text_note(ix-15, iy-20, "-12V INVERTING CONVERTER"))
    notes.append(text_note(ix-15, iy-17, "(IC GND pin connects to -12V output)"))

    # VIN — from +20V (note: IC sees Vin+|Vout| = 32V across VIN-GND)
    labels_list.append(global_label("+20V", ix-13.97-4, iy+10.16, 180, "passive"))
    wires.append(wire(ix-13.97-4, iy+10.16, ix-13.97, iy+10.16))

    # Input caps C13, C14 (between +20V and -12V! = 32V across caps)
    symbols.append(sym("C13", "Device:C", "10u/50V", ix-22, iy+5, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("C14", "Device:C", "10u/50V", ix-27, iy+5, rotation=0,
                        pins={"1":"1", "2":"2"}))
    vin_bus_y2 = iy + 10.16
    wires.append(wire(ix-22, iy+5-3.81, ix-22, vin_bus_y2))
    wires.append(wire(ix-27, iy+5-3.81, ix-27, vin_bus_y2))
    wires.append(wire(ix-22, vin_bus_y2, ix-13.97-4, vin_bus_y2))
    wires.append(wire(ix-27, vin_bus_y2, ix-22, vin_bus_y2))
    junctions_list.append(junction(ix-22, vin_bus_y2))
    # Bottom of input caps → -12V (IC GND), not circuit GND!
    wires.append(wire(ix-22, iy+5+3.81, ix-22, iy+14))
    wires.append(wire(ix-27, iy+5+3.81, ix-27, iy+14))
    labels_list.append(global_label("-12V_RAW", ix-22, iy+14, 270, "passive"))
    labels_list.append(global_label("-12V_RAW", ix-27, iy+14, 270, "passive"))

    # BOOT cap C18
    symbols.append(sym("C18", "Device:C", "10n", ix+20, iy+10.16, rotation=90,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ix+13.97, iy+10.16, ix+20-3.81, iy+10.16))
    wires.append(wire(ix+20+3.81, iy+10.16, ix+28, iy+10.16))
    wires.append(wire(ix+28, iy+10.16, ix+28, iy+5.08))
    labels_list.append(label("SW2", ix+28, iy+5.08))

    # SW pin → inductor L2 → circuit GND (NOT output! This is the inverting topology)
    wires.append(wire(ix+13.97, iy+5.08, ix+28, iy+5.08))
    junctions_list.append(junction(ix+28, iy+5.08))

    # L2 inductor — SW to circuit GND
    symbols.append(sym("L2", "Device:L", "22uH", ix+35, iy+5.08, rotation=90,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ix+28, iy+5.08, ix+35-3.81, iy+5.08))
    # L2 output goes to CIRCUIT GND (0V) in inverting topology
    wires.append(wire(ix+35+3.81, iy+5.08, ix+45, iy+5.08))
    labels_list.append(global_label("GND", ix+45, iy+5.08, 0, "passive"))

    # Output caps C15, C16, C17 — between -12V and circuit GND
    symbols.append(sym("C15", "Device:CP", "100u/25V", ix+45, iy+12, rotation=0,
                        pins={"1":"+", "2":"-"}))
    symbols.append(sym("C16", "Device:C", "22u/25V", ix+50, iy+12, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("C17", "Device:C", "100n", ix+55, iy+12, rotation=0,
                        pins={"1":"1", "2":"2"}))
    for cap_x in [ix+45, ix+50, ix+55]:
        wires.append(wire(cap_x, iy+12-3.81, cap_x, iy+5.08))  # top to GND (circuit)
        junctions_list.append(junction(cap_x, iy+5.08))
        wires.append(wire(cap_x, iy+12+3.81, cap_x, iy+20))
        labels_list.append(global_label("-12V_RAW", cap_x, iy+20, 270, "passive"))

    # EN pin — voltage divider R14/R15 from +20V to -12V
    symbols.append(sym("R14", "Device:R", "100k", ix-22, iy-2, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("R15", "Device:R", "18.7k", ix-22, iy+5+10, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ix-13.97, iy+5.08, ix-22, iy+5.08))
    wires.append(wire(ix-22, iy-2+3.81, ix-22, iy+5.08))
    junctions_list.append(junction(ix-22, iy+5.08))
    wires.append(wire(ix-22, iy+5+10-3.81, ix-22, iy+5.08))
    labels_list.append(global_label("+20V", ix-22, iy-2-3.81-2, 90, "passive"))
    wires.append(wire(ix-22, iy-2-3.81, ix-22, iy-2-3.81-2))
    # Bottom of R15 → -12V (IC GND)
    wires.append(wire(ix-22, iy+5+10+3.81, ix-22, iy+5+10+6))
    labels_list.append(global_label("-12V_RAW", ix-22, iy+5+10+6, 270, "passive"))

    # RT/CLK — R16 to -12V (IC GND reference)
    symbols.append(sym("R16", "Device:R", "51.1k", ix-22, iy-7, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ix-13.97, iy, ix-22, iy))
    wires.append(wire(ix-22, iy, ix-22, iy-7+3.81))
    wires.append(wire(ix-22, iy-7-3.81, ix-22, iy-7-6))
    labels_list.append(global_label("-12V_RAW", ix-22, iy-7-6, 90, "passive"))

    # SS/TR — C19 to -12V (IC GND)
    symbols.append(sym("C19", "Device:C", "1n", ix-18, iy-12, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ix-13.97, iy-5.08, ix-18, iy-5.08))
    wires.append(wire(ix-18, iy-5.08, ix-18, iy-12+3.81))
    wires.append(wire(ix-18, iy-12-3.81, ix-18, iy-12-6))
    labels_list.append(global_label("-12V_RAW", ix-18, iy-12-6, 90, "passive"))

    # FB — voltage divider R12 (from circuit GND) / R13 (to -12V/IC_GND)
    symbols.append(sym("R12", "Device:R", "100k", ix+20, iy-3, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("R13", "Device:R", "7.15k", ix+20, iy+5, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ix+13.97, iy, ix+20, iy))
    wires.append(wire(ix+20, iy, ix+20, iy-3+3.81))
    wires.append(wire(ix+20, iy, ix+20, iy+5-3.81))
    junctions_list.append(junction(ix+20, iy))
    # R12 top → circuit GND (this is the "high" side in inverting topology)
    labels_list.append(global_label("GND", ix+20, iy-3-3.81-2, 90, "passive"))
    wires.append(wire(ix+20, iy-3-3.81, ix+20, iy-3-3.81-2))
    # R13 bottom → -12V (IC GND)
    wires.append(wire(ix+20, iy+5+3.81, ix+20, iy+5+6))
    labels_list.append(global_label("-12V_RAW", ix+20, iy+5+6, 270, "passive"))

    # COMP — R17 + C20 network
    symbols.append(sym("R17", "Device:R", "10k", ix+20, iy-10, rotation=90,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("C20", "Device:C", "4.7n", ix+28, iy-8, rotation=0,
                        pins={"1":"1", "2":"2"}))
    wires.append(wire(ix+13.97, iy-5.08, ix+20-3.81, iy-5.08))
    wires.append(wire(ix+20-3.81, iy-5.08, ix+20-3.81, iy-10))
    wires.append(wire(ix+20+3.81, iy-10, ix+28, iy-10))
    wires.append(wire(ix+28, iy-10, ix+28, iy-8-3.81))
    wires.append(wire(ix+28, iy-8+3.81, ix+28, iy))
    wires.append(wire(ix+28, iy, ix+20, iy))
    junctions_list.append(junction(ix+20, iy))

    # GND of U3 → -12V output rail
    wires.append(wire(ix, iy+16.51, ix, iy+20))
    labels_list.append(global_label("-12V_RAW", ix, iy+20, 270, "passive"))

    # ============================================================
    # SECTION E: Output π-Filters
    # ============================================================
    fx, fy = 120, 85  # +12V filter position

    notes.append(text_note(fx-5, fy-12, "+12V OUTPUT FILTER"))

    # FB1 — ferrite bead
    symbols.append(sym("FB1", "Device:FerriteBead", "10uH/3A", fx, fy, rotation=90,
                        pins={"1":"1", "2":"2"}))
    labels_list.append(global_label("+12V_RAW", fx-3.81-2, fy, 180, "passive"))
    wires.append(wire(fx-3.81-2, fy, fx-3.81, fy))
    fout_x = fx + 3.81 + 2
    wires.append(wire(fx+3.81, fy, fout_x, fy))
    labels_list.append(global_label("+12V", fout_x+3, fy, 0, "passive"))
    wires.append(wire(fout_x, fy, fout_x+3, fy))

    # Post-filter caps C21, C22, C23
    symbols.append(sym("C21", "Device:CP", "100u/25V", fout_x, fy+7, rotation=0,
                        pins={"1":"+", "2":"-"}))
    symbols.append(sym("C22", "Device:C", "10u/25V", fout_x+5, fy+7, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("C23", "Device:C", "100n", fout_x+10, fy+7, rotation=0,
                        pins={"1":"1", "2":"2"}))
    for cx2 in [fout_x, fout_x+5, fout_x+10]:
        wires.append(wire(cx2, fy+7-3.81, cx2, fy))
        junctions_list.append(junction(cx2, fy))
        wires.append(wire(cx2, fy+7+3.81, cx2, fy+14))
        labels_list.append(global_label("GND", cx2, fy+14, 270, "passive"))

    # -12V filter
    fx2, fy2 = 120, 145

    notes.append(text_note(fx2-5, fy2-12, "-12V OUTPUT FILTER"))

    symbols.append(sym("FB2", "Device:FerriteBead", "10uH/3A", fx2, fy2, rotation=90,
                        pins={"1":"1", "2":"2"}))
    labels_list.append(global_label("-12V_RAW", fx2-3.81-2, fy2, 180, "passive"))
    wires.append(wire(fx2-3.81-2, fy2, fx2-3.81, fy2))
    fout2_x = fx2 + 3.81 + 2
    wires.append(wire(fx2+3.81, fy2, fout2_x, fy2))
    labels_list.append(global_label("-12V", fout2_x+3, fy2, 0, "passive"))
    wires.append(wire(fout2_x, fy2, fout2_x+3, fy2))

    symbols.append(sym("C24", "Device:CP", "100u/25V", fout2_x, fy2+7, rotation=0,
                        pins={"1":"+", "2":"-"}))
    symbols.append(sym("C25", "Device:C", "10u/25V", fout2_x+5, fy2+7, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("C26", "Device:C", "100n", fout2_x+10, fy2+7, rotation=0,
                        pins={"1":"1", "2":"2"}))
    for cx3 in [fout2_x, fout2_x+5, fout2_x+10]:
        wires.append(wire(cx3, fy2+7-3.81, cx3, fy2))
        junctions_list.append(junction(cx3, fy2))
        wires.append(wire(cx3, fy2+7+3.81, cx3, fy2+14))
        labels_list.append(global_label("GND", cx3, fy2+14, 270, "passive"))

    # ============================================================
    # SECTION F: Output Connectors & LEDs
    # ============================================================
    ox, oy = 160, 110

    notes.append(text_note(ox-5, oy-15, "OUTPUT CONNECTORS"))

    # J2 — 2x5 Eurorack header
    symbols.append(sym("J2", "Connector:Conn_02x05_Odd_Even", "Eurorack_2x5", ox, oy,
                        pins={str(i): f"Pin_{i}" for i in range(1,11)}))

    # Pin 1,2 → -12V; Pin 3-8 → GND; Pin 9,10 → +12V
    labels_list.append(global_label("-12V", ox-7.62-3, oy+5.08, 180, "passive"))
    wires.append(wire(ox-7.62-3, oy+5.08, ox-7.62, oy+5.08))
    labels_list.append(global_label("-12V", ox+7.62+3, oy+5.08, 0, "passive"))
    wires.append(wire(ox+7.62, oy+5.08, ox+7.62+3, oy+5.08))

    for pin_y_off in [2.54, 0, -2.54]:
        labels_list.append(global_label("GND", ox-7.62-3, oy+pin_y_off, 180, "passive"))
        wires.append(wire(ox-7.62-3, oy+pin_y_off, ox-7.62, oy+pin_y_off))
        labels_list.append(global_label("GND", ox+7.62+3, oy+pin_y_off, 0, "passive"))
        wires.append(wire(ox+7.62, oy+pin_y_off, ox+7.62+3, oy+pin_y_off))

    labels_list.append(global_label("+12V", ox-7.62-3, oy-5.08, 180, "passive"))
    wires.append(wire(ox-7.62-3, oy-5.08, ox-7.62, oy-5.08))
    labels_list.append(global_label("+12V", ox+7.62+3, oy-5.08, 0, "passive"))
    wires.append(wire(ox+7.62, oy-5.08, ox+7.62+3, oy-5.08))

    # J3 — Screw terminal
    symbols.append(sym("J3", "Connector:Screw_Terminal_01x03", "ScrewTerm", ox, oy+25,
                        pins={"1":"1", "2":"2", "3":"3"}))
    labels_list.append(global_label("+12V", ox-6.35-3, oy+25+2.54, 180, "passive"))
    wires.append(wire(ox-6.35-3, oy+25+2.54, ox-6.35, oy+25+2.54))
    labels_list.append(global_label("GND", ox-6.35-3, oy+25, 180, "passive"))
    wires.append(wire(ox-6.35-3, oy+25, ox-6.35, oy+25))
    labels_list.append(global_label("-12V", ox-6.35-3, oy+25-2.54, 180, "passive"))
    wires.append(wire(ox-6.35-3, oy+25-2.54, ox-6.35, oy+25-2.54))

    # LEDs
    lx, ly = 160, 55

    # LED1 — Power indicator (from +20V through R18 and LED1 to GND)
    symbols.append(sym("R18", "Device:R", "1k", lx, ly, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("LED1", "Device:LED", "Green", lx, ly+10, rotation=90,
                        pins={"1":"A", "2":"K"}))
    labels_list.append(global_label("+20V", lx, ly-3.81-2, 90, "passive"))
    wires.append(wire(lx, ly-3.81, lx, ly-3.81-2))
    wires.append(wire(lx, ly+3.81, lx, ly+10-3.81))
    wires.append(wire(lx, ly+10+3.81, lx, ly+10+6))
    labels_list.append(global_label("GND", lx, ly+10+6, 270, "passive"))

    # LED2 — +12V indicator
    symbols.append(sym("R19", "Device:R", "1k", lx+10, ly, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("LED2", "Device:LED", "Green", lx+10, ly+10, rotation=90,
                        pins={"1":"A", "2":"K"}))
    labels_list.append(global_label("+12V", lx+10, ly-3.81-2, 90, "passive"))
    wires.append(wire(lx+10, ly-3.81, lx+10, ly-3.81-2))
    wires.append(wire(lx+10, ly+3.81, lx+10, ly+10-3.81))
    wires.append(wire(lx+10, ly+10+3.81, lx+10, ly+10+6))
    labels_list.append(global_label("GND", lx+10, ly+10+6, 270, "passive"))

    # LED3 — -12V indicator (from GND through R20 and LED3 to -12V)
    symbols.append(sym("R20", "Device:R", "1k", lx+20, ly, rotation=0,
                        pins={"1":"1", "2":"2"}))
    symbols.append(sym("LED3", "Device:LED", "Red", lx+20, ly+10, rotation=90,
                        pins={"1":"A", "2":"K"}))
    labels_list.append(global_label("GND", lx+20, ly-3.81-2, 90, "passive"))
    wires.append(wire(lx+20, ly-3.81, lx+20, ly-3.81-2))
    wires.append(wire(lx+20, ly+3.81, lx+20, ly+10-3.81))
    wires.append(wire(lx+20, ly+10+3.81, lx+20, ly+10+6))
    labels_list.append(global_label("-12V", lx+20, ly+10+6, 270, "passive"))

    # ============================================================
    # Title block note
    # ============================================================
    notes.append(text_note(5, 5, "SYNTH PSU: USB-C PD to ±12V/3A"))
    notes.append(text_note(5, 9, "Rev 1.0 — 2026-03-04"))

    # ============================================================
    # Assemble the schematic file
    # ============================================================
    lib_symbols = "\n".join([
        lib_symbol_resistor(),
        lib_symbol_capacitor(),
        lib_symbol_capacitor_polarized(),
        lib_symbol_inductor(),
        lib_symbol_ferrite_bead(),
        lib_symbol_led(),
        lib_symbol_diode_tvs(),
        lib_symbol_fuse(),
        lib_symbol_usb_c(),
        lib_symbol_ch224k(),
        lib_symbol_tps54560(),
        lib_symbol_connector_2x5(),
        lib_symbol_screw_terminal_3(),
    ])

    schematic = f"""(kicad_sch (version 20230121) (generator "synth_psu_generator")

  (uuid "{uid()}")

  (paper "A3")

  (title_block
    (title "Synth PSU: USB-C PD to ±12V/3A")
    (date "2026-03-04")
    (rev "1.0")
    (company "Open Hardware")
  )

  (lib_symbols
    {lib_symbols}
  )

  {"".join(notes)}
  {"".join(symbols)}
  {"".join(wires)}
  {"".join(labels_list)}
  {"".join(junctions_list)}

  (sheet_instances
    (path "/" (page "1"))
  )
)
"""
    return schematic


def main():
    sch = build_schematic()
    out = os.path.abspath(OUTPUT_PATH)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w') as f:
        f.write(sch)
    print(f"Schematic written to {out}")
    print(f"  File size: {os.path.getsize(out)} bytes")


if __name__ == "__main__":
    main()
