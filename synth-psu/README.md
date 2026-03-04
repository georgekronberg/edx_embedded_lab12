# Analog Audio Synth Power Supply — USB-C PD to ±12V/3A

A complete PCB design for a **dual-rail power supply** optimized for analog audio
synthesizers (Eurorack-compatible). Powered by **USB-C Power Delivery**, it provides
**+12V and -12V at up to 3A per rail** with low-noise output filtering.

---

## Specifications

| Parameter              | Value                         |
|------------------------|-------------------------------|
| Input                  | USB-C PD, 20V / 5A (100W)    |
| +12V Rail              | 12.0V ± 1%, 3A continuous     |
| -12V Rail              | -12.0V ± 1%, 3A continuous    |
| Total Output Power     | 72W                           |
| Output Ripple (target) | < 10mV p-p after π-filter     |
| Efficiency (estimated) | ~85% overall                  |
| PCB Size               | 80 × 60 mm, 2-layer           |
| Copper Weight           | 2 oz (70µm)                   |
| Board Thickness        | 1.6mm FR-4                    |

---

## Circuit Architecture

```
 ┌──────────────────────────────────────────────────────────────────┐
 │                      SYNTH PSU ±12V/3A                          │
 │                                                                  │
 │  USB-C         CH224K              TPS54560 #1 (Buck)           │
 │  ┌───┐        ┌──────┐           ┌──────────────┐              │
 │  │VBUS├──F1───┤VIN    │    20V   │VIN       SW──┤──L1──┬─FB1──┤──→ +12V
 │  │    │  5A   │  PD   ├──────────┤              │      │      │
 │  │CC1 ├─R4────┤CC1    │  ║       │GND    FB──R─┤      │      │
 │  │CC2 ├─R5────┤CC2    │  ║       └──────────────┘    C7,C8    │
 │  │GND ├───┬───┤GND    │  ║              GND           │      │
 │  └───┘   │   └──────┘  ║                             GND     │
 │           │      ║       ║                                      │
 │          GND     ║       ║       TPS54560 #2 (Inverting)        │
 │                  ║       ║       ┌──────────────┐              │
 │          D1      ║       ╠───────┤VIN       SW──┤──L2──┬─FB2──┤──→ -12V
 │         TVS      ║       ║       │              │      │      │
 │                  ║       ║       │GND→(-12V) FB─┤    C15,C16  │
 │         C1,C2    ║       ║       └──────────────┘      │      │
 │        input     ║       ║              ║              GND     │
 │        caps      ║       ║              ║                      │
 │                  ║       ║              ║                      │
 │  ════════════════╩═══════╩══════════════╩══════════════════════│
 │                           GND (0V)                              │
 │                                                                  │
 │  Output Connectors:  [J2: 2×5 Eurorack]  [J3: 3-pos Screw]    │
 │  Status LEDs:        PWR(green) +12V(green) -12V(red)          │
 └──────────────────────────────────────────────────────────────────┘
```

---

## Block Diagram

```
USB-C PD ──→ CH224K (negotiate 20V) ──→ 20V Rail
(100W max)        │                         │
                  │                    ┌────┴────┐
                  │                    │         │
                  │              ┌─────▼───┐ ┌──▼──────┐
                  │              │TPS54560 │ │TPS54560 │
                  │              │ Buck    │ │Inverting│
                  │              │20V→+12V │ │20V→-12V │
                  │              └─────┬───┘ └──┬──────┘
                  │                    │         │
                  │              ┌─────▼───┐ ┌──▼──────┐
                  │              │π-Filter │ │π-Filter │
                  │              │LC+caps  │ │LC+caps  │
                  │              └─────┬───┘ └──┬──────┘
                  │                    │         │
                  GND               +12V      -12V
                                   @ 3A      @ 3A
```

---

## Detailed Schematic Description

### A. USB-C Input Stage

| Ref | Component         | Value/Part        | Notes                          |
|-----|-------------------|-------------------|--------------------------------|
| J1  | USB-C Receptacle  | 16-pin SMD        | VBUS, GND, CC1, CC2 connected |
| F1  | Polyfuse (PTC)    | 5A hold, 1812     | Overcurrent protection         |
| D1  | TVS Diode         | SMBJ24A           | Clamps transients on VBUS      |
| C1  | Ceramic Cap       | 10µF/25V X7R 1210 | Input bulk, near connector     |
| C2  | Electrolytic Cap  | 100µF/25V         | Input bulk, low ESR            |

### B. CH224K USB PD Sink Controller

The **CH224K** (WCH) is a standalone USB PD sink controller that autonomously
negotiates the desired voltage from a USB-C PD source. No microcontroller needed.

| Ref     | Component   | Value/Part        | Notes                           |
|---------|-------------|-------------------|---------------------------------|
| U1      | CH224K      | ESSOP-10          | USB PD 3.0 sink controller      |
| C3      | Ceramic Cap | 1µF/10V 0805      | VDD decoupling                  |
| C4      | Ceramic Cap | 100nF/10V 0805    | VDD HF decoupling               |
| R1–R3   | Resistor    | 0Ω 0805 (bridges) | CFG1–3 to VDD for 20V select    |
| R4, R5  | Resistor    | 5.1kΩ 0805        | CC1, CC2 pull-down (PD sink ID) |

**Voltage Selection:** All three CFG pins tied HIGH through 0Ω bridges → 20V request.
To select a different voltage, remove/change bridges per CH224K datasheet truth table.

### C. +12V Buck Converter (Standard Topology)

Uses the **TPS54560** (TI) — a 60V-input, 5A synchronous buck converter.

**Design Calculations:**
- Duty cycle: D = V_out / V_in = 12 / 20 = **0.60**
- Inductor: L = V_out × (1−D) / (ΔI_L × f_sw) = 12 × 0.4 / (1.5 × 480k) ≈ 6.7µH → **15µH** (lower ripple)
- Inductor ripple current: ΔI_L = 12 × 0.4 / (15µ × 480k) = **0.67A**
- Feedback: V_out = V_ref × (1 + R_top/R_bot) = 0.8 × (1 + 100k/7.15k) = **12.0V**

| Ref  | Component       | Value              | Notes                       |
|------|-----------------|--------------------|-----------------------------|
| U2   | TPS54560DDA     | SOIC-8 PowerPAD    | 60V 5A sync buck            |
| C5   | Ceramic Cap     | 10µF/50V X7R 1210  | Input cap (close to IC)     |
| C6   | Ceramic Cap     | 10µF/50V X7R 1210  | Input cap (second)          |
| L1   | Power Inductor  | 15µH 5A sat        | 12.5mm shielded             |
| C7   | Electrolytic    | 100µF/25V low-ESR  | Output bulk                 |
| C8   | Ceramic Cap     | 22µF/25V X7R 1210  | Output ceramic              |
| C9   | Ceramic Cap     | 100nF 0805         | Output HF bypass            |
| R6   | Resistor        | 100kΩ 0805         | FB divider top              |
| R7   | Resistor        | 7.15kΩ 0805        | FB divider bottom           |
| R8   | Resistor        | 100kΩ 0805         | EN divider top (UVLO)       |
| R9   | Resistor        | 24.9kΩ 0805        | EN divider bottom           |
| C10  | Ceramic Cap     | 10nF 0805          | BOOT capacitor              |
| R10  | Resistor        | 51.1kΩ 0805        | RT/CLK (sets ~480kHz)       |
| C11  | Ceramic Cap     | 1nF 0805           | SS/TR slow-start            |
| C12  | Ceramic Cap     | 4.7nF 0805         | COMP compensation           |
| R11  | Resistor        | 10kΩ 0805          | COMP compensation           |

### D. -12V Inverting Buck-Boost Converter

Uses the **same TPS54560** in an **inverting configuration** per TI Application
Note SLVA458B. The IC's GND pin connects to the −12V output rail (not circuit ground).

**Design Calculations:**
- Effective V_IN (IC perspective): V_in + |V_out| = 20 + 12 = **32V** (< 60V max ✓)
- Duty cycle: D = |V_out| / (V_in + |V_out|) = 12/32 = **0.375**
- Average switch current: I_out / (1−D) = 3 / 0.625 = **4.8A** (< 5A rating ✓)
- Inductor: L = |V_out| × (1−D) / (ΔI_L × f_sw) = 12 × 0.625 / (1.5 × 480k) ≈ 10.4µH → **22µH**
- Peak inductor current: 4.8 + 0.71/2 = **5.16A** → 6A-rated inductor required
- Feedback: Same divider ratio as +12V → |V_out| = 12V

| Ref  | Component       | Value              | Notes                                |
|------|-----------------|--------------------|--------------------------------------|
| U3   | TPS54560DDA     | SOIC-8 PowerPAD    | Same IC, inverting config            |
| C13  | Ceramic Cap     | 10µF/50V X7R 1210  | Input (between +20V and −12V!)       |
| C14  | Ceramic Cap     | 10µF/50V X7R 1210  | Input (second)                       |
| L2   | Power Inductor  | 22µH 6A sat        | 12.5mm shielded                      |
| C15  | Electrolytic    | 100µF/25V low-ESR  | Output (between −12V and GND)        |
| C16  | Ceramic Cap     | 22µF/25V X7R 1210  | Output ceramic                       |
| C17  | Ceramic Cap     | 100nF 0805         | Output HF bypass                     |
| R12  | Resistor        | 100kΩ 0805         | FB divider top (from GND to FB)      |
| R13  | Resistor        | 7.15kΩ 0805        | FB divider bottom (FB to −12V)       |
| R14  | Resistor        | 100kΩ 0805         | EN divider top (from +20V)           |
| R15  | Resistor        | 18.7kΩ 0805        | EN divider bottom (to −12V/IC_GND)   |
| C18  | Ceramic Cap     | 10nF 0805          | BOOT capacitor                       |
| R16  | Resistor        | 51.1kΩ 0805        | RT/CLK (~480kHz)                     |
| C19  | Ceramic Cap     | 1nF 0805           | SS/TR slow-start                     |
| C20  | Ceramic Cap     | 4.7nF 0805         | COMP compensation                    |
| R17  | Resistor        | 10kΩ 0805          | COMP compensation                    |

**Important Note on Inverting Topology:**
In the inverting configuration, the TPS54560's GND pin is NOT connected to circuit
ground. Instead, it connects to the −12V output rail. The input capacitors (C13, C14)
are connected between +20V and −12V (32V across them — use 50V-rated parts).
The feedback divider measures the voltage from circuit GND (0V) to the −12V rail,
with the reference being 0.8V above the IC's GND (which is at −12V).

### E. Output π-Filters (Audio Noise Reduction)

Each rail has a multi-stage output filter to suppress switching noise:

```
Converter Output ──[Ferrite Bead]──┬── Filtered Output
                                    │
                              C_elec + C_ceramic + C_100nF
                                    │
                                   GND
```

| Ref  | Component       | Value              | Notes                     |
|------|-----------------|--------------------|---------------------------|
| FB1  | Ferrite Bead    | ~10µH / 3A 1206    | +12V post-filter          |
| C21  | Electrolytic    | 100µF/25V          | +12V post-filter bulk     |
| C22  | Ceramic Cap     | 10µF/25V 1210      | +12V post-filter ceramic  |
| C23  | Ceramic Cap     | 100nF 0805         | +12V post-filter HF       |
| FB2  | Ferrite Bead    | ~10µH / 3A 1206    | −12V post-filter          |
| C24  | Electrolytic    | 100µF/25V          | −12V post-filter bulk     |
| C25  | Ceramic Cap     | 10µF/25V 1210      | −12V post-filter ceramic  |
| C26  | Ceramic Cap     | 100nF 0805         | −12V post-filter HF       |

### F. Output Connectors & Status LEDs

| Ref     | Component       | Value              | Notes                     |
|---------|-----------------|--------------------|---------------------------|
| J2      | Pin Header      | 2×5, 2.54mm pitch  | Eurorack-style connector  |
| J3      | Screw Terminal  | 3-position, 5.08mm | +12V / GND / −12V        |
| LED1    | Green LED       | 0805               | Power-on indicator        |
| LED2    | Green LED       | 0805               | +12V rail active          |
| LED3    | Red LED         | 0805               | −12V rail active          |
| R18–R20 | Resistor        | 1kΩ 0805           | LED current limiting      |

**Eurorack Power Header (J2) Pinout:**
```
Pin 1  ─ −12V    Pin 2  ─ −12V
Pin 3  ─ GND     Pin 4  ─ GND
Pin 5  ─ GND     Pin 6  ─ GND
Pin 7  ─ GND     Pin 8  ─ GND
Pin 9  ─ +12V    Pin 10 ─ +12V
```
*(Standard Eurorack/Doepfer bus board pinout)*

---

## Power Budget

| Parameter                          | Value      |
|------------------------------------|------------|
| +12V output power                  | 36.0W      |
| −12V output power                  | 36.0W      |
| Total output power                 | 72.0W      |
| +12V converter efficiency (est.)   | ~87%       |
| −12V converter efficiency (est.)   | ~82%       |
| +12V input power                   | 41.4W      |
| −12V input power                   | 43.9W      |
| **Total input power**              | **85.3W**  |
| Input current at 20V               | 4.27A      |
| USB-C PD capability (20V/5A)       | 100W       |
| **Headroom**                       | **14.7W**  |

---

## PCB Layout Notes

- **2-layer board**, 80 × 60 mm, 1.6mm FR-4, **2oz copper**
- **Ground pour** on bottom layer (continuous, via-stitched)
- **Power traces** ≥ 2.5mm wide for 3A paths
- **TPS54560 thermal pads** connected to internal ground plane via thermal vias
- **Input capacitors** placed as close as possible to IC VIN/GND pins
- **Inductor placement** minimizes hot-loop area (SW → L → output cap → GND → IC GND)
- **Feedback traces** routed away from switching nodes, thin traces (0.25mm)
- **USB-C connector** on board edge with strain relief from solder pads

---

## Assembly Notes

1. **Solder order:** SMD passives first (0805 caps/resistors), then ICs, then inductors,
   then through-hole connectors (J2, J3), USB-C connector last.
2. **TPS54560 exposed pad:** Apply solder paste to the thermal pad area. Use hot-air
   or reflow. Ensure good thermal connection — this is the primary heat path.
3. **CH224K:** Verify orientation carefully. Pin 1 marked with dot on silkscreen.
4. **Polarity:** Check electrolytic capacitor orientation. Negative stripe away from + pad.
5. **USB-C:** Many SMD USB-C receptacles have through-hole anchor pins — solder these
   for mechanical strength.

---

## Testing Procedure

1. **Visual inspection** — Check for solder bridges, cold joints, missing components.
2. **Continuity check** — Verify no shorts between +12V, −12V, and GND.
3. **Power-up (current limited)** — Connect a lab supply at 20V with 100mA current limit.
   Verify quiescent current is reasonable (< 50mA with no load).
4. **Voltage check** — Measure +12V rail (expect 12.0V ± 0.2V) and −12V rail
   (expect −12.0V ± 0.2V).
5. **USB-C PD test** — Connect to a 100W USB-C PD charger. Verify CH224K negotiates 20V
   (measure VBUS with multimeter).
6. **Load test** — Apply 1A, 2A, 3A resistive loads to each rail. Verify voltage
   regulation stays within ±1% (11.88–12.12V).
7. **Ripple measurement** — Use oscilloscope with short ground lead. Measure at output
   connector. Target: < 10mV peak-to-peak.
8. **Thermal test** — Run at full load (3A each rail) for 30 minutes. Check IC
   temperatures with thermocouple or IR thermometer. No component should exceed 80°C.

---

## Ordering PCBs

**Recommended settings for JLCPCB / PCBWay / OSH Park:**

| Setting              | Value                    |
|----------------------|--------------------------|
| Layers               | 2                        |
| Dimensions           | 80 × 60 mm              |
| PCB Thickness        | 1.6mm                   |
| Copper Weight        | **2 oz** (important!)    |
| Surface Finish       | HASL or ENIG             |
| Solder Mask Color    | Any (green recommended)  |
| Silkscreen           | White                    |
| Min Track/Space      | 6/6 mil                  |
| Min Drill            | 0.3mm                    |
| Castellated Holes    | No                       |

Upload the `synth-psu-gerbers.zip` file from the `gerber/` directory.

---

## File Listing

```
synth-psu/
├── README.md                          ← This file
├── kicad/
│   ├── synth-psu.kicad_sch           ← KiCad 7 schematic
│   └── synth-psu.kicad_pcb           ← KiCad 7 PCB layout
├── gerber/
│   ├── synth-psu-F_Cu.gtl            ← Front copper
│   ├── synth-psu-B_Cu.gbl            ← Back copper (ground pour)
│   ├── synth-psu-F_SilkS.gto         ← Front silkscreen
│   ├── synth-psu-B_SilkS.gbo         ← Back silkscreen
│   ├── synth-psu-F_Mask.gts          ← Front solder mask
│   ├── synth-psu-B_Mask.gbs          ← Back solder mask
│   ├── synth-psu-Edge_Cuts.gko       ← Board outline
│   ├── synth-psu.drl                  ← Excellon drill file
│   └── synth-psu-gerbers.zip          ← All manufacturing files zipped
├── docs/
│   └── BOM.csv                        ← Bill of Materials
└── scripts/
    ├── generate_schematic.py          ← Schematic generator
    ├── generate_pcb.py                ← PCB layout generator
    ├── generate_gerbers.py            ← Gerber file generator
    └── generate_bom.py                ← BOM generator
```

---

## License

This design is released under the **CERN Open Hardware Licence Version 2 — Permissive (CERN-OHL-P)**.
You are free to use, modify, and distribute this design for any purpose.

---

## Revision History

| Rev | Date       | Changes                    |
|-----|------------|----------------------------|
| 1.0 | 2026-03-04 | Initial design release     |
