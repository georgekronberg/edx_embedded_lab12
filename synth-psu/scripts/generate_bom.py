#!/usr/bin/env python3
"""
Generate Bill of Materials (BOM) for the Synth PSU ±12V/3A.

Outputs a CSV file with:
  Reference, Quantity, Value, Package, Description, Manufacturer, MPN, LCSC#, ~Unit Price
"""

import csv
import os

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), '..', 'docs', 'BOM.csv')

# ──────────────────────────────────────────────────────────────
# BOM data
# ──────────────────────────────────────────────────────────────
BOM = [
    # (References, Qty, Value, Package, Description, Manufacturer, MPN, LCSC, Price_USD)

    # ── Connectors ──
    ("J1", 1, "USB-C", "USB-C 16-pin SMD",
     "USB Type-C receptacle, SMD mid-mount",
     "GCT", "USB4125-GF-A", "C2688138", 0.65),

    ("J2", 1, "2x5 Header", "PinHeader 2x05 P2.54mm",
     "2x5 pin header, vertical, 2.54mm pitch (Eurorack power)",
     "Ckmtw", "C124389", "C124389", 0.08),

    ("J3", 1, "Screw Terminal", "TerminalBlock 3-pos 5.08mm",
     "3-position screw terminal block, 5.08mm pitch",
     "Dinkle", "DT-126-A03BE", "C8269", 0.25),

    # ── ICs ──
    ("U1", 1, "CH224K", "ESSOP-10",
     "USB PD 3.0 sink controller, autonomous 5V/9V/12V/15V/20V",
     "WCH", "CH224K", "C970725", 0.35),

    ("U2, U3", 2, "TPS54560DDA", "SOIC-8 PowerPAD",
     "60V input, 5A synchronous step-down converter",
     "Texas Instruments", "TPS54560DDAR", "C130095", 1.50),

    # ── Inductors ──
    ("L1", 1, "15µH", "12.5x12.5mm SMD",
     "15µH shielded power inductor, 5A saturation, DCR<50mΩ",
     "Bourns", "SRR1260A-150M", "C408335", 0.85),

    ("L2", 1, "22µH", "12.5x12.5mm SMD",
     "22µH shielded power inductor, 6A saturation, DCR<40mΩ",
     "Bourns", "SRR1260A-220M", "C408337", 0.90),

    # ── Ferrite Beads ──
    ("FB1, FB2", 2, "~10µH / 3A", "1206",
     "Ferrite bead, 100Ω@100MHz, 3A rated, low DCR",
     "Murata", "BLM31PG100SN1L", "C85840", 0.05),

    # ── Protection ──
    ("D1", 1, "SMBJ24A", "SMB (DO-214AA)",
     "24V TVS diode, 600W peak pulse, unidirectional",
     "Littelfuse", "SMBJ24A", "C123799", 0.12),

    ("F1", 1, "5A PTC", "1812 (4532 Metric)",
     "Resettable polyfuse, 5A hold / 10A trip, 30V",
     "Bourns", "MF-MSMF500/30X", "C17313", 0.15),

    # ── Ceramic Capacitors (10µF/50V X7R 1210) ──
    ("C1", 1, "10µF/25V", "1210 X7R",
     "MLCC ceramic capacitor, 10µF, 25V, X7R",
     "Samsung", "CL32B106KBJNNE", "C24538", 0.08),

    ("C5, C6, C13, C14", 4, "10µF/50V", "1210 X7R",
     "MLCC ceramic capacitor, 10µF, 50V, X7R (converter input)",
     "Samsung", "CL32B106KAJNNNE", "C26097", 0.12),

    # ── Ceramic Capacitors (22µF/25V X7R 1210) ──
    ("C8, C16", 2, "22µF/25V", "1210 X7R",
     "MLCC ceramic capacitor, 22µF, 25V, X7R (converter output)",
     "Samsung", "CL32B226KOJNNNE", "C45792", 0.15),

    # ── Ceramic Capacitors (10µF/25V 1210, post-filter) ──
    ("C22, C25", 2, "10µF/25V", "1210 X7R",
     "MLCC ceramic capacitor, 10µF, 25V, X7R (output filter)",
     "Samsung", "CL32B106KBJNNE", "C24538", 0.08),

    # ── Electrolytic Capacitors ──
    ("C2, C7, C15, C21, C24", 5, "100µF/25V", "8x10.5mm SMD electrolytic",
     "Aluminum electrolytic, 100µF, 25V, low ESR",
     "Nichicon", "UCD1E101MNL1GS", "C131596", 0.18),

    # ── Small Ceramic Capacitors ──
    ("C3", 1, "1µF/10V", "0805 X7R",
     "MLCC, 1µF, 10V, X7R (CH224K VDD decoupling)",
     "Samsung", "CL21B105KBFNNNE", "C28323", 0.01),

    ("C4, C9, C17, C23, C26", 5, "100nF/50V", "0805 X5R",
     "MLCC, 100nF, 50V, X5R (bypass/decoupling)",
     "Samsung", "CL21B104KBCNNNC", "C1711", 0.01),

    ("C10, C18", 2, "10nF/50V", "0805 C0G",
     "MLCC, 10nF, 50V, C0G/NP0 (BOOT capacitor)",
     "Samsung", "CL21C103JBCNNNC", "C1720", 0.01),

    ("C11, C19", 2, "1nF/50V", "0805 C0G",
     "MLCC, 1nF, 50V, C0G/NP0 (slow-start)",
     "Samsung", "CL21C102JBCNNNC", "C1724", 0.01),

    ("C12, C20", 2, "4.7nF/50V", "0805 C0G",
     "MLCC, 4.7nF, 50V, C0G/NP0 (compensation)",
     "Samsung", "CL21C472JBCNNNC", "C1728", 0.01),

    # ── Resistors ──
    ("R1, R2, R3", 3, "0Ω", "0805",
     "Zero-ohm jumper / solder bridge (CH224K CFG to VDD for 20V)",
     "Yageo", "RC0805JR-070RL", "C17477", 0.01),

    ("R4, R5", 2, "5.1kΩ", "0805 1%",
     "5.1kΩ resistor (USB-C CC pull-down, required for PD sink)",
     "Yageo", "RC0805FR-075K1L", "C27834", 0.01),

    ("R6, R12", 2, "100kΩ", "0805 1%",
     "100kΩ resistor (FB divider top, sets Vout=12V)",
     "Yageo", "RC0805FR-07100KL", "C17407", 0.01),

    ("R8, R14", 2, "100kΩ", "0805 1%",
     "100kΩ resistor (EN divider top, UVLO)",
     "Yageo", "RC0805FR-07100KL", "C17407", 0.01),

    ("R7, R13", 2, "7.15kΩ", "0805 1%",
     "7.15kΩ resistor (FB divider bottom, Vout=0.8×(1+100k/7.15k)=12.0V)",
     "Yageo", "RC0805FR-077K15L", "C114604", 0.01),

    ("R9", 1, "24.9kΩ", "0805 1%",
     "24.9kΩ resistor (EN divider bottom, +12V converter UVLO ~6V)",
     "Yageo", "RC0805FR-0724K9L", "C25955", 0.01),

    ("R10, R16", 2, "51.1kΩ", "0805 1%",
     "51.1kΩ resistor (RT/CLK, sets ~480kHz switching frequency)",
     "Yageo", "RC0805FR-0751K1L", "C27898", 0.01),

    ("R11, R17", 2, "10kΩ", "0805 1%",
     "10kΩ resistor (COMP compensation network)",
     "Yageo", "RC0805FR-0710KL", "C17414", 0.01),

    ("R15", 1, "18.7kΩ", "0805 1%",
     "18.7kΩ resistor (EN divider bottom, -12V converter UVLO)",
     "Yageo", "RC0805FR-0718K7L", "C137835", 0.01),

    ("R18, R19, R20", 3, "1kΩ", "0805 1%",
     "1kΩ resistor (LED current limiting, ~10mA at 12V)",
     "Yageo", "RC0805FR-071KL", "C17513", 0.01),

    # ── LEDs ──
    ("LED1, LED2", 2, "Green", "0805",
     "Green LED, 0805, Vf~2.0V, 20mA (power & +12V indicators)",
     "Everlight", "19-217/GHC-YR1S2/3T", "C72043", 0.02),

    ("LED3", 1, "Red", "0805",
     "Red LED, 0805, Vf~1.8V, 20mA (-12V indicator)",
     "Everlight", "19-217/R6C-AL1M2VY/3T", "C72037", 0.02),
]


def main():
    out = os.path.abspath(OUTPUT_PATH)
    os.makedirs(os.path.dirname(out), exist_ok=True)

    with open(out, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            "Reference(s)", "Qty", "Value", "Package/Footprint",
            "Description", "Manufacturer", "MPN",
            "LCSC Part#", "~Unit Price (USD)"
        ])

        total_cost = 0
        total_parts = 0
        for row in BOM:
            ref, qty, val, pkg, desc, mfr, mpn, lcsc, price = row
            writer.writerow([ref, qty, val, pkg, desc, mfr, mpn, lcsc, f"${price:.2f}"])
            total_cost += qty * price
            total_parts += qty

        writer.writerow([])
        writer.writerow(["", "", "", "", "", "", "", "TOTAL PARTS:", total_parts])
        writer.writerow(["", "", "", "", "", "", "", "EST. TOTAL COST:", f"${total_cost:.2f}"])
        writer.writerow([])
        writer.writerow(["", "", "", "", "Notes:"])
        writer.writerow(["", "", "", "", "- Prices are approximate, sourced from LCSC/Digikey (2026 pricing)"])
        writer.writerow(["", "", "", "", "- LCSC Part# provided for JLC PCB assembly service"])
        writer.writerow(["", "", "", "", "- R1-R3 (0 ohm) are solder bridges for CH224K CFG pin config"])
        writer.writerow(["", "", "", "", "  Remove/change to select different PD voltage (see CH224K datasheet)"])
        writer.writerow(["", "", "", "", "- R7/R13 (7.15k) are critical for output voltage accuracy - use 1% tolerance"])
        writer.writerow(["", "", "", "", "- C5/C6/C13/C14 MUST be 50V rated (input caps see up to 32V in inverting mode)"])
        writer.writerow(["", "", "", "", "- L2 MUST be rated for 6A+ saturation current (inverting mode peak = 5.2A)"])
        writer.writerow(["", "", "", "", "- PCB should be ordered with 2oz copper for adequate current handling"])

    print(f"BOM written to {out}")
    print(f"  Total unique line items: {len(BOM)}")
    print(f"  Total component count: {total_parts}")
    print(f"  Estimated BOM cost: ${total_cost:.2f}")


if __name__ == "__main__":
    main()
