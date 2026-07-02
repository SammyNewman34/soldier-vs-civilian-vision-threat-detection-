# Vivado Bitstream Recreation Guide

This document explains how to recreate the custom FPGA bitstream (`kr260_gpio_2_wrapper.bit`) used to drive GPIO outputs on the Kria KR260 via PYNQ.

## Prerequisites

- Vivado Design Suite 2023.1 (with Kria KR260 board files installed)
- The Kria KR260 board definition added under `Boards` in Vivado

---

## Steps

### 1. Create Project
- Launch Vivado → **Create Project** → **RTL Project**
- Select the **Kria KR260** board under *Boards*
- Complete the setup wizard

### 2. Build the Block Design
- Open **IP Integrator** → **Create Block Design**
- Add the **Zynq UltraScale+ MPSoC** block and run **Block Automation** (enables PS config and AXI interfaces)
- Add the **AXI GPIO** IP:
  - Channel 1 width = **8 bits**
  - Direction = **Output**
- Run **Connection Automation** to generate the AXI Interconnect automatically
- Regenerate layout for clarity

### 3. Add Constraints File (.xdc)
Create a new constraints file and paste the PMOD1 pin mappings:

```tcl
set_property PACKAGE_PIN H12 [get_ports {gpio_rtl_tri_o[0]}]
set_property IOSTANDARD LVCMOS33 [get_ports {gpio_rtl_tri_o[0]}]

set_property PACKAGE_PIN B10 [get_ports {gpio_rtl_tri_o[1]}]
set_property IOSTANDARD LVCMOS33 [get_ports {gpio_rtl_tri_o[1]}]

set_property PACKAGE_PIN E10 [get_ports {gpio_rtl_tri_o[2]}]
set_property IOSTANDARD LVCMOS33 [get_ports {gpio_rtl_tri_o[2]}]

set_property PACKAGE_PIN E12 [get_ports {gpio_rtl_tri_o[3]}]
set_property IOSTANDARD LVCMOS33 [get_ports {gpio_rtl_tri_o[3]}]

set_property PACKAGE_PIN D10 [get_ports {gpio_rtl_tri_o[4]}]
set_property IOSTANDARD LVCMOS33 [get_ports {gpio_rtl_tri_o[4]}]

set_property PACKAGE_PIN D11 [get_ports {gpio_rtl_tri_o[5]}]
set_property IOSTANDARD LVCMOS33 [get_ports {gpio_rtl_tri_o[5]}]

set_property PACKAGE_PIN C11 [get_ports {gpio_rtl_tri_o[6]}]
set_property IOSTANDARD LVCMOS33 [get_ports {gpio_rtl_tri_o[6]}]

set_property PACKAGE_PIN B11 [get_ports {gpio_rtl_tri_o[7]}]
set_property IOSTANDARD LVCMOS33 [get_ports {gpio_rtl_tri_o[7]}]
```

### 4. Generate Bitstream
- Right-click the block design → **Create HDL Wrapper** (let Vivado manage it)
- Click **Generate Bitstream** (runs Synthesis → Implementation → Bitstream)
- When complete: **File → Export → Export Hardware → Include Bitstream**

### 5. Output Files
Copy these two files to the Jupyter workspace on your KR260:

| File | Purpose |
|---|---|
| `kr260_gpio_2_wrapper.bit` | Programs the FPGA fabric |
| `kr260_gpio_2_wrapper.hwh` | Hardware metadata used by PYNQ |

---

## PMOD1 Pin Reference

| Pin | Signal | FPGA Pin | GPIO Bit | Used For |
|---|---|---|---|---|
| 1 | PMOD1_IO1_HDA11 | H12 | GPIO[0] | Green LED (Soldier) |
| 2 | PMOD1_IO5_HDA15 | E10 | GPIO[1] | Red LED + Buzzer (Civilian) |
| 3–8 | ... | ... | GPIO[2–7] | Available for expansion |
| 9–10 | — | — | GND | Ground |
| 11–12 | — | — | 3.3V | Power |

> Note: The PYNQ overlay refers to the GPIO block as `axi_gpio_0`.
